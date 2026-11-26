from typing import List, Optional
from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy import func, or_
from sqlalchemy.orm import Session, joinedload

from app.core.database import get_db
from app.models.event import Article, Event, Review
from app.schemas.event import EventOut, EventReviewRequest
from app.services.pipeline import run_pipeline

router = APIRouter()


@router.get("/events", response_model=List[EventOut])
def list_events(
    category: Optional[str] = Query(default=None),
    severity: Optional[str] = Query(default=None),
    search: Optional[str] = Query(default=None),
    reviewed: Optional[bool] = Query(default=None),
    db: Session = Depends(get_db),
):
    query = db.query(Event).options(joinedload(Event.articles), joinedload(Event.reviews))

    if category and category != "All":
        query = query.filter(Event.category == category)
    if severity and severity != "All":
        query = query.filter(Event.severity == severity)
    if reviewed is not None:
        query = query.filter(Event.is_reviewed == reviewed)
    if search:
        term = f"%{search.strip()}%"
        query = query.filter(
            or_(
                Event.title.ilike(term),
                Event.summary.ilike(term),
                Event.location_name.ilike(term),
            )
        )

    return query.order_by(Event.id.desc()).all()


@router.get("/events/geojson")
def list_events_geojson(
    category: Optional[str] = Query(default=None),
    severity: Optional[str] = Query(default=None),
    search: Optional[str] = Query(default=None),
    db: Session = Depends(get_db),
):
    events = list_events(category=category, severity=severity, search=search, db=db)
    features = [
        {
            "type": "Feature",
            "geometry": {"type": "Point", "coordinates": [e.lon, e.lat]},
            "properties": {
                "id": e.id,
                "title": e.title,
                "summary": e.summary,
                "category": e.category,
                "severity": e.severity,
                "location_name": e.location_name,
                "event_date": e.event_date,
                "geo_accuracy": e.geo_accuracy,
                "is_reviewed": e.is_reviewed,
                "article_count": len(e.articles),
            },
        }
        for e in events
    ]
    return {"type": "FeatureCollection", "features": features}


@router.post("/pipeline/run")
def trigger_pipeline(max_new: int = Query(default=5, ge=1, le=20)):
    return run_pipeline(max_new=max_new)


@router.post("/events/{event_id}/review", response_model=EventOut)
def review_event(
    event_id: int,
    payload: EventReviewRequest,
    db: Session = Depends(get_db),
):
    event = (
        db.query(Event)
        .options(joinedload(Event.articles), joinedload(Event.reviews))
        .filter(Event.id == event_id)
        .first()
    )
    if not event:
        raise HTTPException(status_code=404, detail="Event not found")

    review = Review(
        event_id=event.id,
        previous_category=event.category,
        new_category=payload.category or event.category,
        previous_severity=event.severity,
        new_severity=payload.severity or event.severity,
        previous_location=event.location_name,
        new_location=payload.location_name or event.location_name,
        notes=payload.notes,
    )

    if payload.category:
        event.category = payload.category
    if payload.severity:
        event.severity = payload.severity
    if payload.location_name:
        event.location_name = payload.location_name

    event.is_reviewed = True
    db.add(review)
    db.commit()
    db.refresh(event)
    return event


@router.get("/metrics")
def get_metrics(db: Session = Depends(get_db)):
    total_events = db.query(Event).count()
    total_articles = db.query(Article).count()
    reviewed_events = db.query(Event).filter(Event.is_reviewed.is_(True)).count()
    high_severity = db.query(Event).filter(Event.severity == "High").count()
    avg_time = db.query(func.avg(Event.processing_time_sec)).scalar()

    return {
        "total_events": total_events,
        "total_articles": total_articles,
        "reviewed_events": reviewed_events,
        "reviewed_pct": round((reviewed_events / total_events) * 100, 1) if total_events else 0.0,
        "high_severity_events": high_severity,
        "avg_processing_time_sec": round(float(avg_time), 2) if avg_time else 0.0,
    }