import pytest
from fastapi.testclient import TestClient
from backend.app.main import app
from backend.app.database import SessionLocal
from backend.app.models.parking_slot import ParkingSlot
from backend.app.services.seed_service import seed_parking_database

client = TestClient(app)

@pytest.fixture(autouse=True)
def setup_test_db():
    db = SessionLocal()
    seed_parking_database(db)
    yield db
    db.close()

def test_phase_6_1_admin_dashboard_rendering(setup_test_db):
    # Test 1: Admin Dashboard page loads successfully
    res = client.get("/admin/dashboard")
    assert res.status_code == 200
    assert "Admin Dashboard Overview" in res.text
    assert "TOTAL CAPACITY" in res.text
    assert "42" in res.text

def test_phase_6_1_stats_api_capacity_and_counts(setup_test_db):
    # Test 2 & 3: Total capacity = 42 and counts are distinct
    res = client.get("/api/v1/reports/stats")
    assert res.status_code == 200
    stats = res.json()
    
    assert stats["total_slots"] == 42
    avail = stats["available_slots"]
    occ = stats["occupied_slots"]
    resv = stats["reserved_slots"]
    assert avail + occ + resv == 42

def test_phase_6_1_reservation_update_reflection(setup_test_db):
    db = setup_test_db
    
    # Get initial stats
    init_stats = client.get("/api/v1/reports/stats").json()
    init_resv = init_stats["reserved_slots"]

    # Test 4: Create a reservation and verify statistics update
    slot = db.query(ParkingSlot).filter(ParkingSlot.status == "available").first()
    assert slot is not None

    res_data = client.post("/api/v1/reservations", json={
        "slot_id": slot.id,
        "user_name": "Phase 6.1 Driver",
        "vehicle_number": "P61-TEST",
        "phone_number": "1234567890"
    })
    assert res_data.status_code == 201

    updated_stats = client.get("/api/v1/reports/stats").json()
    assert updated_stats["reserved_slots"] == init_resv + 1
    assert updated_stats["total_slots"] == 42
    assert updated_stats["available_slots"] + updated_stats["occupied_slots"] + updated_stats["reserved_slots"] == 42

def test_phase_6_1_recommendation_eligibility(setup_test_db):
    db = setup_test_db

    # Test 5: Verify recommended slot is AVAILABLE only
    rec = client.get("/api/parking-recommendation?strategy=nearest").json()
    rec_num = rec.get("recommended_slot_number")

    if rec_num:
        slot_obj = db.query(ParkingSlot).filter(ParkingSlot.slot_number == rec_num).first()
        assert slot_obj is not None
        assert slot_obj.status.lower() == "available"

def test_phase_6_1_recent_reservations_api(setup_test_db):
    # Test 6: Verify recent reservations retrieval
    res = client.get("/api/v1/reservations?limit=5&sort_by=created_at")
    assert res.status_code == 200
    res_list = res.json()
    assert isinstance(res_list, list)

def test_phase_6_1_user_portal_untouched(setup_test_db):
    # Test 8: User Parking Map and Results pages still work
    res_map = client.get("/parking-map")
    assert res_map.status_code == 200

    res_results = client.get("/results")
    assert res_results.status_code == 200
