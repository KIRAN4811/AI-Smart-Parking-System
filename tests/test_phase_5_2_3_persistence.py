import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker

from backend.app.main import app
from backend.app.database import Base, get_db
from backend.app.models.parking_slot import ParkingSlot
from backend.app.models.reservation import Reservation
from backend.app.schemas.parking_slot import SlotStatusEnum

SQLALCHEMY_DATABASE_URL = "sqlite:///./test_phase_5_2_3.db"
engine = create_engine(SQLALCHEMY_DATABASE_URL, connect_args={"check_same_thread": False})
TestingSessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)


@pytest.fixture(scope="function")
def test_db():
    Base.metadata.create_all(bind=engine)
    db = TestingSessionLocal()

    # Seed 5 test slots (#01 to #05)
    for i in range(1, 6):
        slot_num = f"{i:02d}"
        existing = db.query(ParkingSlot).filter(ParkingSlot.slot_number == slot_num).first()
        if not existing:
            slot = ParkingSlot(
                slot_number=slot_num,
                status="available",
                x_coordinate=10.0 * i,
                y_coordinate=20.0 * i,
                width=5.0,
                height=8.0
            )
            db.add(slot)
    db.commit()

    try:
        yield db
    finally:
        db.close()
        Base.metadata.drop_all(bind=engine)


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


def test_reservation_persistence_and_sync(client, test_db):
    """
    Verify full Phase 5.2.3 persistence lifecycle:
    1. Slot #02 is initially AVAILABLE.
    2. Reserve Slot #02 via POST /api/v1/reservations.
    3. Verify slot in DB is RESERVED and active reservation exists.
    4. Query GET /api/v1/reservations?status=ACTIVE returns Slot #02.
    5. Cancel reservation via PUT /api/v1/reservations/{res_id}/cancel.
    6. Verify Slot #02 is RELEASED back to AVAILABLE.
    7. Verify OCCUPIED slots remain OCCUPIED.
    """
    # 1. Check initial state
    slot2 = test_db.query(ParkingSlot).filter(ParkingSlot.slot_number == "02").first()
    assert slot2.status == "available"

    # Set Slot #03 to occupied to verify Test 6 rule
    slot3 = test_db.query(ParkingSlot).filter(ParkingSlot.slot_number == "03").first()
    slot3.status = "occupied"
    test_db.commit()

    # 2. Reserve Slot #02 (Test 1)
    res_post = client.post("/api/v1/reservations", json={
        "slot_id": slot2.id,
        "user_name": "Test Driver",
        "vehicle_number": "AP-35-AX-4821",
        "phone_number": "+91-9876543210"
    })
    assert res_post.status_code == 201
    res_data = res_post.json()
    res_id = res_data["reservation_id"]
    assert res_id.startswith("RES-")

    # 3. Verify DB state (Test 2 / Test 3 Backend Source of Truth)
    test_db.refresh(slot2)
    assert slot2.status == "reserved"

    # 4. GET /api/v1/reservations?status=ACTIVE (Source of truth for frontend map load)
    active_res = client.get("/api/v1/reservations?status=ACTIVE")
    assert active_res.status_code == 200
    active_list = active_res.json()
    assert len(active_list) == 1
    assert active_list[0]["reservation_id"] == res_id
    assert active_list[0]["slot_number"] == "02"

    # 5. Cancel reservation (Test 5)
    cancel_res = client.put(f"/api/v1/reservations/{res_id}/cancel")
    assert cancel_res.status_code == 200

    # 6. Verify slot status restored to available after cancellation sync
    test_db.refresh(slot2)
    assert slot2.status == "available"

    active_after = client.get("/api/v1/reservations?status=ACTIVE")
    assert active_after.status_code == 200
    assert len(active_after.json()) == 0

    # 7. Verify OCCUPIED slot #03 was unaffected (Test 6)
    test_db.refresh(slot3)
    assert slot3.status == "occupied"
