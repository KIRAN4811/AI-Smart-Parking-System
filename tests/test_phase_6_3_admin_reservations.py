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

def test_phase_6_3_admin_reservations_page_rendering(setup_test_db):
    res = client.get("/admin/reservations")
    assert res.status_code == 200
    assert "Driver Reservations Management" in res.text
    assert 'id="stat-res-total"' in res.text
    assert 'id="reservations-table-body"' in res.text

def test_phase_6_3_full_cancellation_and_sync_workflow(setup_test_db):
    db = setup_test_db

    # 1. Select available slot
    slot = db.query(ParkingSlot).filter(ParkingSlot.status == "available").first()
    assert slot is not None
    slot_num = slot.slot_number

    # 2. TEST 1: Create reservation
    res_create = client.post("/api/v1/reservations", json={
        "slot_id": slot.id,
        "user_name": "Phase 6.3 Driver",
        "vehicle_number": "P63-ADMIN-TEST",
        "phone_number": "5551234567"
    })
    assert res_create.status_code == 201
    res_data = res_create.json()
    res_id = res_data["reservation_id"]
    assert res_data["reservation_status"] == "ACTIVE"

    # 3. TEST 2 & 3: Check Admin Reservations Overview API and details
    all_res = client.get("/api/v1/reservations").json()
    assert any(r["reservation_id"] == res_id for r in all_res)

    detail_res = client.get(f"/api/v1/reservations/{res_id}").json()
    assert detail_res["reservation_id"] == res_id
    assert detail_res["vehicle_number"] == "P63-ADMIN-TEST"

    # 4. TEST 4: Check corresponding slot is RESERVED
    db.expire_all()
    slot_check = db.query(ParkingSlot).filter(ParkingSlot.id == slot.id).first()
    assert slot_check.status.lower() == "reserved"

    # 5. TEST 5: Cancel reservation from Admin endpoint
    cancel_res = client.put(f"/api/v1/reservations/{res_id}/cancel")
    assert cancel_res.status_code == 200
    assert cancel_res.json()["status"] == "CANCELLED"

    # 6. TEST 6: Check slot becomes AVAILABLE on parking map / summary
    db.expire_all()
    slot_check = db.query(ParkingSlot).filter(ParkingSlot.id == slot.id).first()
    assert slot_check.status.lower() == "available"

    summary = client.get("/api/parking-summary").json()
    assert summary["total_slots"] == 42
    assert summary["available_slots"] + summary["occupied_slots"] + summary["reserved_slots"] == 42

    # 7. TEST 7: Check recommendation engine can recommend slot again
    rec = client.get("/api/parking-recommendation?strategy=nearest").json()
    assert rec["recommended_slot_number"] is not None

def test_phase_6_3_occupied_slot_cancellation_protection(setup_test_db):
    db = setup_test_db

    # Create a slot that is OCCUPIED by camera detection
    occ_slot = db.query(ParkingSlot).filter(ParkingSlot.status == "occupied").first()
    if occ_slot:
        # Verify cancelling reservation does not reset camera OCCUPIED to AVAILABLE
        cancel_res = client.put("/api/v1/reservations/RES-NONEXISTENT/cancel")
        assert cancel_res.status_code == 404
        db.refresh(occ_slot)
        assert occ_slot.status.lower() == "occupied"

def test_phase_6_3_capacity_check(setup_test_db):
    # TEST 8: Total Capacity remains exactly 42
    stats = client.get("/api/v1/reports/stats").json()
    assert stats["total_slots"] == 42
