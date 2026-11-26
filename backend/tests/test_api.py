import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

from app.core.database import Base, get_db
from app.main import app
from app.models.event import Article, Event
from app.schemas.event import ExtractedEvent
from app.services.geocoder import haversine_km

# Use an in-memory SQLite DB so tests run fast and isolated
TEST_ENGINE = create_engine(
    "sqlite://",
    connect_args={"check_same_thread": False},
    poolclass=StaticPool,
)
TestingSessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=TEST_ENGINE)


def override_get_db():
    db = TestingSessionLocal()
    try:
        yield db
    finally:
        db.close()


app.dependency_overrides[get_db] = override_get_db
client = TestClient(app)


@pytest.fixture(autouse=True)
def setup_db():
    Base.metadata.create_all(bind=TEST_ENGINE)
    yield
    Base.metadata.drop_all(bind=TEST_ENGINE)


def test_health_endpoint():
    res = client.get("/health")
    assert res.status_code == 200
    assert res.json()["status"] == "ok"


def test_extracted_event_schema_validation():
    ev = ExtractedEvent(
        category="Flood",
        location="Bellandur",
        severity="High",
        description="Heavy rain caused waterlogging near Bellandur.",
        entities=["BBMP"],
    )
    assert ev.category == "Flood"
    assert ev.severity == "High"


def test_haversine_distance_bengaluru():
    # Distance between MG Road and Koramangala (~4.8 km)
    dist = haversine_km(12.9756, 77.6066, 12.9352, 77.6245)
    assert 4.0 < dist < 6.0


def test_events_list_review_and_metrics():
    db = TestingSessionLocal()
    event = Event(
        title="Waterlogging reported on Outer Ring Road",
        summary="Heavy rain slowed traffic near Bellandur.",
        category="Weather",
        severity="Medium",
        location_name="Bellandur",
        lat=12.9320,
        lon=77.6843,
        geo_accuracy="medium (neighbourhood)",
        processing_time_sec=1.5,
    )
    db.add(event)
    db.flush()
    db.add(
        Article(
            event_id=event.id,
            title="Waterlogging reported on Outer Ring Road",
            source="The Hindu - Bengaluru",
            url="https://example.com/bellandur-rain",
        )
    )
    db.commit()
    event_id = event.id
    db.close()

    # 1. List events
    list_res = client.get("/api/v1/events")
    assert list_res.status_code == 200
    assert len(list_res.json()) == 1

    # 2. Submit human review (correct category to Flood & severity to High)
    rev_res = client.post(
        f"/api/v1/events/{event_id}/review",
        json={"category": "Flood", "severity": "High", "notes": "Confirmed waterlogging"},
    )
    assert rev_res.status_code == 200
    data = rev_res.json()
    assert data["category"] == "Flood"
    assert data["severity"] == "High"
    assert data["is_reviewed"] is True

    # 3. Verify metrics updated
    met_res = client.get("/api/v1/metrics")
    assert met_res.status_code == 200
    metrics = met_res.json()
    assert metrics["total_events"] == 1
    assert metrics["reviewed_events"] == 1
    assert metrics["high_severity_events"] == 1