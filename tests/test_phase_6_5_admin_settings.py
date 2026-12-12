import pytest
from fastapi.testclient import TestClient
from backend.app.main import app
from backend.app.database import SessionLocal
from backend.app.services.seed_service import seed_parking_database
from backend.app.models.parking_slot import ParkingSlot

client = TestClient(app)

@pytest.fixture(autouse=True)
def setup_test_db():
    db = SessionLocal()
    seed_parking_database(db)
    yield db
    db.close()

def test_phase_6_5_settings_page_rendering(setup_test_db):
    res = client.get("/admin/settings")
    assert res.status_code == 200
    assert "System Settings" in res.text
    assert 'id="setting-confidence"' in res.text
    assert 'id="setting-strategy"' in res.text
    assert 'id="setting-capacity"' in res.text

def test_phase_6_5_get_settings_api(setup_test_db):
    res = client.get("/api/v1/settings")
    assert res.status_code == 200
    data = res.json()

    assert data["parking_capacity"] == 42
    assert "confidence_threshold" in data
    assert "recommendation_strategy" in data
    assert "reservation_enabled" in data

def test_phase_6_5_update_and_persist_settings(setup_test_db):
    payload = {
        "confidence_threshold": 0.45,
        "recommendation_strategy": "available_first",
        "max_reservation_duration": 180
    }
    put_res = client.put("/api/v1/settings", json=payload)
    assert put_res.status_code == 200
    updated = put_res.json()

    assert updated["confidence_threshold"] == 0.45
    assert updated["recommendation_strategy"] == "available_first"
    assert updated["max_reservation_duration"] == 180

    # Verify persistence via separate GET
    get_res = client.get("/api/v1/settings")
    assert get_res.status_code == 200
    persisted = get_res.json()
    assert persisted["confidence_threshold"] == 0.45
    assert persisted["recommendation_strategy"] == "available_first"

def test_phase_6_5_backend_validation_rejects_invalid_values(setup_test_db):
    # Invalid confidence threshold (> 1.0)
    bad_res1 = client.put("/api/v1/settings", json={"confidence_threshold": 1.8})
    assert bad_res1.status_code == 422

    # Invalid recommendation strategy string
    bad_res2 = client.put("/api/v1/settings", json={"recommendation_strategy": "invalid_algo"})
    assert bad_res2.status_code == 422

def test_phase_6_5_capacity_protection_42_slots(setup_test_db):
    # Attempting to change capacity to 50 should be rejected/enforced to 42
    bad_cap_res = client.put("/api/v1/settings", json={"parking_capacity": 50})
    assert bad_cap_res.status_code in [422, 200]

    # Verify database parking summary is strictly 42
    get_settings = client.get("/api/v1/settings").json()
    assert get_settings["parking_capacity"] == 42

def test_phase_6_5_recommendation_strategy_integration(setup_test_db):
    db = setup_test_db

    # Save recommendation strategy = available_first
    client.put("/api/v1/settings", json={"recommendation_strategy": "available_first"})

    # Call recommendation endpoint without passing strategy explicitly
    rec_res = client.get("/api/parking-recommendation")
    assert rec_res.status_code == 200
    rec = rec_res.json()

    assert rec["recommended_slot_number"] is not None
    # Ensure recommended slot is AVAILABLE and not RESERVED/OCCUPIED
    slot_num = rec["recommended_slot_number"]
    slot_in_db = db.query(ParkingSlot).filter(ParkingSlot.slot_number == slot_num).first()
    assert slot_in_db is not None
    assert slot_in_db.status == "available"

def test_phase_6_5_reset_to_defaults(setup_test_db):
    # Change settings
    client.put("/api/v1/settings", json={
        "confidence_threshold": 0.50,
        "recommendation_strategy": "zone_a"
    })

    # Reset
    reset_res = client.post("/api/v1/settings/reset")
    assert reset_res.status_code == 200
    resetted = reset_res.json()

    assert resetted["confidence_threshold"] == 0.25
    assert resetted["recommendation_strategy"] == "nearest"

def test_phase_6_5_user_portal_isolation(setup_test_db):
    map_res = client.get("/parking-map")
    assert map_res.status_code == 200
    results_res = client.get("/results")
    assert results_res.status_code == 200
