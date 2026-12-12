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

def test_phase_6_2_admin_parking_mgmt_page_rendering(setup_test_db):
    # Test 1 & 2: Admin Parking Management page loads with exactly 42 total slots
    res = client.get("/admin/parking-management")
    assert res.status_code == 200
    assert "Parking Management" in res.text
    assert 'id="admin-total-slots"' in res.text
    assert 'id="admin-slot-search"' in res.text
    assert 'id="admin-slot-filter"' in res.text
    assert 'id="admin-slots-grid"' in res.text

def test_phase_6_2_parking_slots_api_count(setup_test_db):
    # Test 2: Exactly 42 slots in API
    res = client.get("/api/parking-slots")
    assert res.status_code == 200
    slots = res.json()
    assert len(slots) == 42

def test_phase_6_2_status_separation_and_reservation_linking(setup_test_db):
    db = setup_test_db

    # Get initial slots
    slots_res = client.get("/api/parking-slots").json()
    assert len(slots_res) == 42

    # Find an available slot
    slot_avail = db.query(ParkingSlot).filter(ParkingSlot.status == "available").first()
    assert slot_avail is not None

    # Create a reservation for slot_avail
    res = client.post("/api/v1/reservations", json={
        "slot_id": slot_avail.id,
        "user_name": "Phase 6.2 Admin Test Driver",
        "vehicle_number": "ADMIN-62",
        "phone_number": "9998887777"
    })
    assert res.status_code == 201
    res_data = res.json()
    assert res_data["reservation_status"] == "ACTIVE"

    # Test 3 & 4 & 5: Check active reservations API & reserved state reflection
    res_active = client.get("/api/v1/reservations?status=ACTIVE")
    assert res_active.status_code == 200
    active_list = res_active.json()
    assert any(r["slot_number"] == slot_avail.slot_number for r in active_list)

    # Test 6: Verify persistence on refresh (re-querying backend)
    summary_res = client.get("/api/parking-summary").json()
    assert summary_res["total_slots"] == 42
    assert summary_res["reserved_slots"] >= 1
    assert summary_res["available_slots"] + summary_res["occupied_slots"] + summary_res["reserved_slots"] == 42

def test_phase_6_2_user_parking_map_untouched(setup_test_db):
    # Test 10: User Parking Map page still works
    res = client.get("/parking-map")
    assert res.status_code == 200
    assert "Interactive Map" in res.text or "parking_map.png" in res.text
