import time
from itertools import zip_longest
from typing import Optional
import feedparser
import httpx
from sqlalchemy.orm import Session

from app.ai.extractor import cosine_similarity, extract_event, get_embedding
from app.core.database import SessionLocal
from app.models.event import Article, Event
from app.services.geocoder import geocode_location, haversine_km, load_cache

HEADERS = {"User-Agent": "SignalDesk-v1.0/1.0"}

RSS_FEEDS = [
    {"source": "The Hindu - Bengaluru", "url": "https://www.thehindu.com/news/cities/bangalore/feeder/default.rss"},
    {"source": "Times of India - Bengaluru", "url": "https://timesofindia.indiatimes.com/rssfeeds/-2128833038.cms"},
    {"source": "Deccan Herald - Bengaluru", "url": "https://www.deccanherald.com/rss/bengaluru.rss"},
    {"source": "Indian Express - Bengaluru", "url": "https://indianexpress.com/section/cities/bangalore/feed/"},
    {"source": "Citizen Matters - Bengaluru", "url": "https://bengaluru.citizenmatters.in/feed"},
]


def _word_overlap_ratio(text_a: str, text_b: str) -> float:
    words_a = {w.lower() for w in text_a.split() if len(w) > 3}
    words_b = {w.lower() for w in text_b.split() if len(w) > 3}
    if not words_a or not words_b:
        return 0.0
    return len(words_a & words_b) / min(len(words_a), len(words_b))


def _find_matching_event(
    db: Session,
    category: str,
    lat: float,
    lon: float,
    title: str,
    summary: str,
    client: httpx.Client,
) -> Optional[Event]:
    """Finds an existing recent event in the same category and within 4 km."""
    candidates = (
        db.query(Event)
        .filter(Event.category == category)
        .order_by(Event.id.desc())
        .limit(25)
        .all()
    )

    new_text = f"{title}. {summary}"
    new_vec = get_embedding(new_text, client)

    for cand in candidates:
        dist_km = haversine_km(lat, lon, cand.lat, cand.lon)
        if dist_km > 4.0:
            continue

        cand_text = f"{cand.title}. {cand.summary or ''}"
        if new_vec is not None:
            cand_vec = get_embedding(cand_text, client)
            if cand_vec is not None and cosine_similarity(new_vec, cand_vec) >= 0.62:
                return cand
        else:
            if _word_overlap_ratio(new_text, cand_text) >= 0.35:
                return cand

    return None


def run_pipeline(max_new: int = 6) -> dict:
    db = SessionLocal()
    cache = load_cache()

    newly_processed = 0
    merged_into_existing = 0
    duplicates_skipped = 0
    failed = 0

    try:
        existing_urls = {row[0] for row in db.query(Article.url).all()}
        feed_batches = []

        with httpx.Client(timeout=15.0, headers=HEADERS, follow_redirects=True) as client:
            for feed_info in RSS_FEEDS:
                try:
                    resp = client.get(feed_info["url"])
                    resp.raise_for_status()
                    parsed = feedparser.parse(resp.text)
                    feed_batches.append([(feed_info["source"], e) for e in parsed.entries])
                except Exception as e:
                    print(f"Failed feed {feed_info['source']}: {e}")

            for round_items in zip_longest(*feed_batches):
                for item in round_items:
                    if item is None or newly_processed >= max_new:
                        continue

                    source_name, entry = item
                    url = entry.get("link", "").strip()
                    title = entry.get("title", "").strip()
                    if not url or not title:
                        continue

                    if url in existing_urls:
                        duplicates_skipped += 1
                        continue

                    raw_summary = entry.get("summary", "").strip()
                    full_text = f"{title}. {raw_summary}"[:1000]

                    t0 = time.perf_counter()
                    extracted = extract_event(full_text, client)
                    if not extracted:
                        failed += 1
                        continue

                    lat, lon, accuracy = geocode_location(extracted.location, cache, client)
                    elapsed = round(time.perf_counter() - t0, 2)

                    matched_event = _find_matching_event(
                        db,
                        extracted.category,
                        lat,
                        lon,
                        title,
                        extracted.description,
                        client,
                    )

                    if matched_event:
                        event = matched_event
                        merged_into_existing += 1
                    else:
                        event = Event(
                            title=title,
                            summary=extracted.description,
                            category=extracted.category,
                            severity=extracted.severity,
                            location_name=extracted.location,
                            event_date=extracted.event_date,
                            lat=lat,
                            lon=lon,
                            geo_accuracy=accuracy,
                            entities=", ".join(extracted.entities) if extracted.entities else None,
                            processing_time_sec=elapsed,
                        )
                        db.add(event)
                        db.flush()

                    article = Article(
                        event_id=event.id,
                        title=title,
                        description=raw_summary[:500] if raw_summary else None,
                        source=source_name,
                        url=url,
                        published_at=entry.get("published", ""),
                    )
                    db.add(article)
                    db.commit()
                    existing_urls.add(url)
                    newly_processed += 1

                if newly_processed >= max_new:
                    break

        return {
            "newly_processed": newly_processed,
            "merged_into_existing": merged_into_existing,
            "duplicates_skipped": duplicates_skipped,
            "failed": failed,
            "total_events": db.query(Event).count(),
            "total_articles": db.query(Article).count(),
        }
    finally:
        db.close()