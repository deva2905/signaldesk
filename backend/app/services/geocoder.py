import json
import math
import time
from pathlib import Path
from typing import Tuple
import httpx

CACHE_FILE = Path(__file__).resolve().parents[2] / "geocode_cache.json"
BENGALURU_CENTER = (12.9716, 77.5946)
NOMINATIM_URL = "https://nominatim.openstreetmap.org/search"
HEADERS = {"User-Agent": "SignalDesk-v1.0 (bengaluru-event-intelligence)"}


def load_cache() -> dict:
    if CACHE_FILE.exists():
        try:
            return json.loads(CACHE_FILE.read_text(encoding="utf-8"))
        except Exception:
            return {}
    return {}


def save_cache(cache: dict) -> None:
    try:
        CACHE_FILE.write_text(json.dumps(cache, indent=2), encoding="utf-8")
    except Exception:
        pass


def haversine_km(lat1: float, lon1: float, lat2: float, lon2: float) -> float:
    r = 6371.0
    dlat = math.radians(lat2 - lat1)
    dlon = math.radians(lon2 - lon1)
    a = (
        math.sin(dlat / 2) ** 2
        + math.cos(math.radians(lat1))
        * math.cos(math.radians(lat2))
        * math.sin(dlon / 2) ** 2
    )
    return 2 * r * math.asin(math.sqrt(a))


def geocode_location(
    location_name: str, cache: dict, client: httpx.Client
) -> Tuple[float, float, str]:
    clean_name = (location_name or "").strip()
    if not clean_name or clean_name.lower() in {"bengaluru", "bangalore", "unknown", "none"}:
        return BENGALURU_CENTER[0], BENGALURU_CENTER[1], "low (city-level)"

    cache_key = clean_name.lower()
    if cache_key in cache:
        c = cache[cache_key]
        return c["lat"], c["lon"], c["accuracy"]

    params = {
        "q": f"{clean_name}, Bengaluru, Karnataka, India",
        "format": "json",
        "limit": 1,
        "viewbox": "77.35,13.20,77.85,12.75",
        "bounded": 1,
    }

    try:
        time.sleep(1.1)  # Respect Nominatim 1 req/sec rate limit
        resp = client.get(NOMINATIM_URL, params=params, headers=HEADERS, timeout=10.0)
        resp.raise_for_status()
        results = resp.json()
        if results:
            hit = results[0]
            lat = float(hit["lat"])
            lon = float(hit["lon"])
            place_type = hit.get("type", "")
            if place_type in {"road", "station", "hospital", "school", "building", "park"}:
                accuracy = f"high ({place_type})"
            else:
                accuracy = f"medium ({place_type or 'locality'})"

            cache[cache_key] = {"lat": lat, "lon": lon, "accuracy": accuracy}
            save_cache(cache)
            return lat, lon, accuracy
    except Exception as e:
        print(f"Geocoding error for '{clean_name}': {e}")

    return BENGALURU_CENTER[0], BENGALURU_CENTER[1], "low (fallback)"