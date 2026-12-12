import pytest
from fastapi.testclient import TestClient
from backend.app.main import app
from backend.app.database import SessionLocal, engine, Base
from backend.app.models.parking_slot import ParkingSlot
from backend.app.models.reservation import Reservation
from backend.app.services.guidance_service import ParkingGuidanceEngine
from backend.app.services.seed_service import seed_parking_database

client = TestClient(app)

@pytest.fixture(autouse=True)
def setup_test_db():
    db = SessionLocal()
    seed_parking_database(db)
    yield db
    db.close()

def test_fix1_reserved_slots_never_recommended(setup_test_db):
    db = setup_test_db
    
    # Verify initial recommendation
    res = client.get("/api/parking-recommendation?strategy=nearest")
    assert res.status_code == 200
    initial_rec = res.json()["recommended_slot_number"]
    assert initial_rec is not None

    # Test 1: Reserve Slot #05
    slot_05 = db.query(ParkingSlot).filter(ParkingSlot.slot_number == "05").first()
    assert slot_05 is not None
    
    # Create active reservation for Slot #05
    res_response = client.post("/api/v1/reservations", json={
        "slot_id": slot_05.id,
        "user_name": "Test Driver 05",
        "vehicle_number": "TEST-05",
        "phone_number": "1234567890"
    })
    assert res_response.status_code == 201

    # Verify Slot #05 is RESERVED
    db.refresh(slot_05)
    assert slot_05.status.lower() == "reserved"

    # Get fresh recommendation
    rec_res = client.get("/api/parking-recommendation?strategy=nearest")
    assert rec_res.status_code == 200
    new_rec = rec_res.json()["recommended_slot_number"]

    # Slot #05 must NOT be recommended
    assert new_rec != "05"

    # Test 2: Confirm another AVAILABLE slot is recommended
    assert new_rec is not None
    rec_slot_obj = db.query(ParkingSlot).filter(ParkingSlot.slot_number == new_rec).first()
    assert rec_slot_obj.status.lower() == "available"

    # Test 3: Reserve several slots (#01, #02, #03, #04, #08)
    for num in ["01", "02", "03", "04", "08"]:
        s = db.query(ParkingSlot).filter(ParkingSlot.slot_number == num).first()
        if s and s.status.lower() == "available":
            client.post("/api/v1/reservations", json={
                "slot_id": s.id,
                "user_name": f"Test Driver {num}",
                "vehicle_number": f"TEST-{num}",
                "phone_number": "9999999999"
            })

    # Verify recommendation excludes all reserved slots
    multi_rec = client.get("/api/parking-recommendation?strategy=nearest").json()
    multi_rec_num = multi_rec["recommended_slot_number"]
    assert multi_rec_num not in ["01", "02", "03", "04", "05", "08"]

def test_fix2_total_capacity_is_42(setup_test_db):
    db = setup_test_db
    
    # Test 4 & 5: Summary endpoints return total_slots = 42
    summary = client.get("/api/parking-summary").json()
    assert summary["total_slots"] == 42

    # Test 6: Available + Occupied + Reserved = 42
    avail = summary["available_slots"]
    occ = summary["occupied_slots"]
    res = summary["reserved_slots"]
    assert avail + occ + res == 42
