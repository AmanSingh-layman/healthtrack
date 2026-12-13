from datetime import datetime, timedelta, timezone

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

from app.database import Base, get_db
from app.main import app


@pytest.fixture()
def client():
    """Provide a TestClient backed by a fresh in-memory SQLite database per test."""
    test_engine = create_engine(
        "sqlite:///:memory:",
        connect_args={"check_same_thread": False},
        poolclass=StaticPool,
    )
    TestingSessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=test_engine)
    Base.metadata.create_all(bind=test_engine)

    def override_get_db():
        db = TestingSessionLocal()
        try:
            yield db
        finally:
            db.close()

    app.dependency_overrides[get_db] = override_get_db
    with TestClient(app) as test_client:
        yield test_client
    app.dependency_overrides.clear()
    Base.metadata.drop_all(bind=test_engine)


def test_health_and_frontend_served(client):
    health = client.get("/api/health")
    assert health.status_code == 200
    assert health.json() == {"status": "ok"}

    home = client.get("/")
    assert home.status_code == 200
    assert "HealthTrack" in home.text


def test_store_and_retrieve_at_least_five_unique_logs(client):
    """Must #1: Store and retrieve >= 5 symptom logs with unique timestamps for one patient."""
    base_time = datetime(2026, 12, 1, 9, 0, 0, tzinfo=timezone.utc)
    for i in range(5):
        payload = {
            "patient_id": "patient_alpha",
            "symptom_description": f"Symptom entry {i + 1}",
            "severity": (i % 10) + 1,
            "timestamp": (base_time + timedelta(hours=i * 6)).isoformat(),
        }
        res = client.post("/api/symptoms", json=payload)
        assert res.status_code == 201
        body = res.json()
        assert body["message"] == "Symptom log recorded successfully."
        assert body["data"]["patient_id"] == "patient_alpha"

    list_res = client.get("/api/symptoms/patient_alpha")
    assert list_res.status_code == 200
    logs = list_res.json()
    assert len(logs) == 5
    timestamps = [entry["timestamp"] for entry in logs]
    assert len(set(timestamps)) == 5


@pytest.mark.parametrize(
    "invalid_payload",
    [
        {"patient_id": "p1", "symptom_description": "", "severity": 5},
        {"patient_id": "p1", "symptom_description": "    ", "severity": 5},
        {"patient_id": "   ", "symptom_description": "Cough", "severity": 5},
        {"patient_id": "p1", "symptom_description": "Headache", "severity": 0},
        {"patient_id": "p1", "symptom_description": "Headache", "severity": -2},
        {"patient_id": "p1", "symptom_description": "Headache", "severity": 11},
        {"patient_id": "p1", "symptom_description": "Headache", "severity": 5.5},
        {"patient_id": "p1", "symptom_description": "Headache", "severity": "severe"},
        {"patient_id": "p1", "symptom_description": "Headache", "severity": True},
    ],
)
def test_submit_symptom_rejects_invalid_inputs(client, invalid_payload):
    """Must #2: Reject empty descriptions, empty patient IDs, and out-of-range/non-int severities."""
    res = client.post("/api/symptoms", json=invalid_payload)
    assert res.status_code == 422
    body = res.json()
    assert "message" in body and len(body["message"]) > 0


def test_submit_symptom_accepts_boundary_severities(client):
    """Must #2 boundary check: severity 1 and 10 are both valid."""
    for sev in (1, 10):
        res = client.post(
            "/api/symptoms",
            json={"patient_id": "p_bounds", "symptom_description": f"Severity {sev}", "severity": sev},
        )
        assert res.status_code == 201
        assert res.json()["data"]["severity"] == sev


def test_retrieve_logs_sorted_ascending_and_isolated_by_patient(client):
    """Must #3: Return logs for a specific patient sorted ascending by timestamp."""
    timestamps = [
        datetime(2026, 12, 10, 14, 0, tzinfo=timezone.utc),
        datetime(2026, 12, 2, 8, 30, tzinfo=timezone.utc),
        datetime(2026, 12, 5, 19, 15, tzinfo=timezone.utc),
    ]
    # Insert intentionally out of order
    for idx, ts in enumerate(timestamps):
        res = client.post(
            "/api/symptoms",
            json={
                "patient_id": "patient_sort",
                "symptom_description": f"Log {idx}",
                "severity": 4,
                "timestamp": ts.isoformat(),
            },
        )
        assert res.status_code == 201

    # Insert another patient's log to verify isolation
    client.post(
        "/api/symptoms",
        json={
            "patient_id": "other_patient",
            "symptom_description": "Unrelated symptom",
            "severity": 9,
        },
    )

    res = client.get("/api/symptoms/patient_sort")
    assert res.status_code == 200
    logs = res.json()
    assert len(logs) == 3

    returned_ts = [datetime.fromisoformat(item["timestamp"].replace("Z", "+00:00")) for item in logs]
    assert returned_ts == sorted(returned_ts)
    assert all(item["patient_id"] == "patient_sort" for item in logs)


def test_retrieve_logs_for_unknown_patient_returns_empty_list(client):
    res = client.get("/api/symptoms/nonexistent_patient")
    assert res.status_code == 200
    assert res.json() == []


def test_30_day_trends_averages_same_day_and_excludes_old_entries(client):
    """Could #1: Compute daily average severity over the last 30 days only."""
    now = datetime.now(timezone.utc)
    day_recent = (now - timedelta(days=2)).replace(hour=10, minute=0, second=0, microsecond=0)
    day_older_in_window = (now - timedelta(days=10)).replace(hour=12, minute=0, second=0, microsecond=0)
    day_outside_window = (now - timedelta(days=45)).replace(hour=12, minute=0, second=0, microsecond=0)

    entries = [
        # Two logs on the same day -> average should be (4 + 8) / 2 = 6.0
        ("Morning headache", 4, day_recent),
        ("Evening migraine", 8, day_recent + timedelta(hours=6)),
        # One log 10 days ago -> average 2.0
        ("Mild fatigue", 2, day_older_in_window),
        # One log 45 days ago -> must be excluded from 30-day window
        ("Old flu symptom", 10, day_outside_window),
    ]

    for desc, sev, ts in entries:
        res = client.post(
            "/api/symptoms",
            json={
                "patient_id": "patient_trend",
                "symptom_description": desc,
                "severity": sev,
                "timestamp": ts.isoformat(),
            },
        )
        assert res.status_code == 201

    res = client.get("/api/symptoms/patient_trend/trends")
    assert res.status_code == 200
    body = res.json()

    assert body["window_days"] == 30
    assert body["total_entries"] == 3
    assert body["overall_average_severity"] == round((4 + 8 + 2) / 3, 2)
    assert len(body["daily_trends"]) == 2

    by_date = {point["date"]: point for point in body["daily_trends"]}
    assert by_date[day_recent.strftime("%Y-%m-%d")]["average_severity"] == 6.0
    assert by_date[day_recent.strftime("%Y-%m-%d")]["entry_count"] == 2
    assert by_date[day_older_in_window.strftime("%Y-%m-%d")]["average_severity"] == 2.0
    assert day_outside_window.strftime("%Y-%m-%d") not in by_date