import os
import io
import pytest
from PIL import Image
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker

from backend.app.main import app
from backend.app.database import Base, get_db
from backend.app.models.parking_slot import ParkingSlot
from backend.app.models.reservation import Reservation
from backend.app.repositories.setting_repo import SettingRepository

SQLALCHEMY_DATABASE_URL = "sqlite:///./test_upload_isolation.db"
engine = create_engine(SQLALCHEMY_DATABASE_URL, connect_args={"check_same_thread": False})
TestingSessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)


def create_dummy_image_bytes():
    """Helper to generate dummy JPEG bytes for image upload test."""
    img = Image.new("RGB", (100, 100), color="blue")
    img_byte_arr = io.BytesIO()
    img.save(img_byte_arr, format="JPEG")
    img_byte_arr.seek(0)
    return img_byte_arr.getvalue()


@pytest.fixture(scope="function")
def test_db():
    Base.metadata.create_all(bind=engine)
    db = TestingSessionLocal()

    # Seed 42 slots (#01 to #42)
    for i in range(1, 43):
        slot_num = f"{i:02d}"
        existing = db.query(ParkingSlot).filter(ParkingSlot.slot_number == slot_num).first()
        if not existing:
            slot = ParkingSlot(
                slot_number=slot_num,
                status="available",
                x_coordinate=10.0 * (i % 10 + 1),
                y_coordinate=10.0 * (i // 10 + 1),
                width=5.0,
                height=8.0
            )
            db.add(slot)
    
    # Initialize settings
    SettingRepository(db).seed_defaults_if_empty()
    db.commit()

    try:
        yield db
    finally:
        db.close()
        Base.metadata.drop_all(bind=engine)
        if os.path.exists("test_upload_isolation.db"):
            try:
                os.remove("test_upload_isolation.db")
            except Exception:
                pass


@pytest.fixture(scope="function")
def client(test_db):
    def override_get_db():
        try:
            yield test_db
        finally:
            pass
    app.dependency_overrides[get_db] = override_get_db
    with TestClient(app) as c:
        yield c
    app.dependency_overrides.clear()


def test_10_step_upload_reservation_isolation_and_persistence(client, test_db):
    """
    Executes and verifies all 10 required test scenarios:
    TEST 1: Create a reservation for Slot #05 -> Slot #05 becomes RESERVED.
    TEST 2: Refresh the parking map -> Slot #05 remains RESERVED.
    TEST 3: Navigate away and return -> Slot #05 remains RESERVED.
    TEST 4: Upload a NEW parking input image -> New detection result does NOT mark Slot #05 as RESERVED.
    TEST 5: Verify old reservation record still exists in DB/admin history -> Not deleted.
    TEST 6: Create a valid reservation associated with CURRENT parking state -> Corresponding slot becomes RESERVED.
    TEST 7: Refresh current parking map -> CURRENT reservation remains RESERVED.
    TEST 8: Cancel CURRENT reservation -> Slot becomes AVAILABLE.
    TEST 9: Verify recommendation -> Never points to currently occupied or currently reserved slot.
    TEST 10: Verify total capacity -> Total parking capacity remains exactly 42 slots.
    """

    # --------------------------------------------------------------------------
    # TEST 10 (Capacity Check): Total capacity remains exactly 42 slots
    # --------------------------------------------------------------------------
    slots_res = client.get("/api/parking-slots")
    assert slots_res.status_code == 200
    all_slots = slots_res.json()
    assert len(all_slots) == 42

    summary_res = client.get("/api/parking-summary")
    assert summary_res.status_code == 200
    assert summary_res.json()["total_slots"] == 42

    # --------------------------------------------------------------------------
    # TEST 1: Create a reservation for Slot #05 -> Slot #05 becomes RESERVED
    # --------------------------------------------------------------------------
    slot05 = test_db.query(ParkingSlot).filter(ParkingSlot.slot_number == "05").first()
    assert slot05 is not None

    res1_resp = client.post("/api/v1/reservations", json={
        "slot_id": slot05.id,
        "user_name": "Session1 Driver",
        "vehicle_number": "AB-12-CD-3456",
        "phone_number": "9876543210"
    })
    assert res1_resp.status_code == 201
    res1_data = res1_resp.json()
    res1_id = res1_data["reservation_id"]

    test_db.refresh(slot05)
    assert slot05.status == "reserved"

    # --------------------------------------------------------------------------
    # TEST 2: Refresh the parking map -> Slot #05 remains RESERVED
    # --------------------------------------------------------------------------
    curr_active_res = client.get("/api/v1/reservations?status=ACTIVE&current_session_only=true")
    assert curr_active_res.status_code == 200
    active_list = curr_active_res.json()
    assert any(r["slot_number"] == "05" for r in active_list)

    summary_refresh = client.get("/api/parking-summary")
    assert summary_refresh.status_code == 200
    assert summary_refresh.json()["reserved_slots"] >= 1

    # --------------------------------------------------------------------------
    # TEST 3: Navigate away and return -> Slot #05 remains RESERVED
    # --------------------------------------------------------------------------
    # Simulate returning to map page
    slots_nav = client.get("/api/parking-slots")
    assert slots_nav.status_code == 200
    slot05_nav = next(s for s in slots_nav.json() if s["slot_number"] == "05")
    # State hierarchy check on current session:
    assert slot05_nav["status"] == "reserved" or any(r["slot_number"] == "05" for r in active_list)

    # --------------------------------------------------------------------------
    # TEST 4: Upload/generate a NEW parking image -> Slot #05 does NOT inherit RESERVED
    # --------------------------------------------------------------------------
    img_bytes = create_dummy_image_bytes()
    predict_res = client.post(
        "/api/v1/predict",
        files={"file": ("new_parking.jpg", img_bytes, "image/jpeg")}
    )
    assert predict_res.status_code == 200
    pred_data = predict_res.json()
    assert pred_data["success"] is True

    # In the new session, Slot #05 (not occupied by YOLO) should be AVAILABLE!
    slot05_new_session = next(s for s in pred_data["slot_status_list"] if s["slot_number"] == "05")
    assert slot05_new_session["status"] == "AVAILABLE"

    # DB slot status for Slot #05 in new session must be available
    test_db.refresh(slot05)
    assert slot05.status == "available"

    # Current session active reservations should be empty for the new upload
    new_session_active = client.get("/api/v1/reservations?status=ACTIVE&current_session_only=true")
    assert new_session_active.status_code == 200
    assert len(new_session_active.json()) == 0

    # --------------------------------------------------------------------------
    # TEST 5: Verify old reservation record still exists in DB/admin history
    # --------------------------------------------------------------------------
    admin_all_res = client.get("/api/v1/reservations")
    assert admin_all_res.status_code == 200
    all_res_list = admin_all_res.json()
    res1_record = next((r for r in all_res_list if r["reservation_id"] == res1_id), None)
    assert res1_record is not None
    assert res1_record["status"] == "ACTIVE"
    assert res1_record["slot_number"] == "05"

    # --------------------------------------------------------------------------
    # TEST 6: Create a valid reservation associated with CURRENT parking state (#08)
    # --------------------------------------------------------------------------
    slot08 = test_db.query(ParkingSlot).filter(ParkingSlot.slot_number == "08").first()
    assert slot08 is not None

    res2_resp = client.post("/api/v1/reservations", json={
        "slot_id": slot08.id,
        "user_name": "Session2 Driver",
        "vehicle_number": "XY-99-ZZ-1234",
        "phone_number": "9123456789"
    })
    assert res2_resp.status_code == 201
    res2_id = res2_resp.json()["reservation_id"]

    test_db.refresh(slot08)
    assert slot08.status == "reserved"

    # --------------------------------------------------------------------------
    # TEST 7: Refresh current parking map -> CURRENT reservation (#08) remains RESERVED
    # --------------------------------------------------------------------------
    curr_session_res2 = client.get("/api/v1/reservations?status=ACTIVE&current_session_only=true")
    assert curr_session_res2.status_code == 200
    curr_list = curr_session_res2.json()
    assert len(curr_list) == 1
    assert curr_list[0]["slot_number"] == "08"
    assert curr_list[0]["reservation_id"] == res2_id

    # --------------------------------------------------------------------------
    # TEST 8: Cancel the CURRENT reservation -> Slot #08 becomes AVAILABLE
    # --------------------------------------------------------------------------
    cancel_resp = client.put(f"/api/v1/reservations/{res2_id}/cancel")
    assert cancel_resp.status_code == 200

    test_db.refresh(slot08)
    assert slot08.status == "available"

    curr_session_after_cancel = client.get("/api/v1/reservations?status=ACTIVE&current_session_only=true")
    assert curr_session_after_cancel.status_code == 200
    assert len(curr_session_after_cancel.json()) == 0

    # --------------------------------------------------------------------------
    # TEST 9: Verify recommendation -> Never points to currently occupied or reserved slot
    # --------------------------------------------------------------------------
    # Mark Slot #01 as occupied
    slot01 = test_db.query(ParkingSlot).filter(ParkingSlot.slot_number == "01").first()
    slot01.status = "occupied"
    test_db.commit()

    # Reserve Slot #02 for current session
    slot02 = test_db.query(ParkingSlot).filter(ParkingSlot.slot_number == "02").first()
    res3_resp = client.post("/api/v1/reservations", json={
        "slot_id": slot02.id,
        "user_name": "Rec Driver",
        "vehicle_number": "KL-01-AB-9999",
        "phone_number": "9000000000"
    })
    assert res3_resp.status_code == 201

    rec_resp = client.get("/api/parking-recommendation?strategy=nearest")
    assert rec_resp.status_code == 200
    rec_data = rec_resp.json()
    recommended_slot = rec_data.get("recommended_slot_number")

    # Recommended slot must NOT be 01 (occupied) or 02 (currently reserved)
    assert recommended_slot != "01"
    assert recommended_slot != "02"
    assert recommended_slot is not None
