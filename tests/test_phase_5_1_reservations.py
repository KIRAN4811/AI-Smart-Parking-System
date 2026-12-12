import pytest
from datetime import datetime
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker

from backend.app.main import app
from backend.app.database import Base, get_db
from backend.app.models.parking_slot import ParkingSlot
from backend.app.models.reservation import Reservation
from backend.app.services.reservation_service import ReservationService
from backend.app.schemas.reservation import ReservationCreate

# Test DB Setup
SQLALCHEMY_DATABASE_URL = "sqlite:///./test_reservations.db"
engine = create_engine(SQLALCHEMY_DATABASE_URL, connect_args={"check_same_thread": False})
TestingSessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)

@pytest.fixture(scope="function")
def test_db():
    Base.metadata.create_all(bind=engine)
    db = TestingSessionLocal()

    # Seed 5 test slots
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


def test_auto_generate_reservation_id(test_db):
    """Verify automatic generation of RES-000001 format."""
    slot = test_db.query(ParkingSlot).filter(ParkingSlot.status == "available").first()
    service = ReservationService(test_db)
    
    payload1 = ReservationCreate(
        slot_id=slot.id,
        user_name="John Doe",
        vehicle_number="KA-01-HH-1234"
    )
    res1 = service.create_reservation(payload1)
    assert res1["reservation_id"].startswith("RES-")
    assert len(res1["reservation_id"]) == 10  # RES-000001
    assert res1["reservation_status"] == "ACTIVE"


def test_slot_status_synchronization(test_db):
    """Verify AVAILABLE -> RESERVED on creation, and RESERVED -> AVAILABLE on cancellation."""
    slot = test_db.query(ParkingSlot).filter(ParkingSlot.status == "available").first()
    assert slot.status == "available"

    service = ReservationService(test_db)
    payload = ReservationCreate(
        slot_id=slot.id,
        user_name="Jane Smith",
        vehicle_number="KA-02-XY-9999"
    )
    res = service.create_reservation(payload)

    # Check slot status changed to reserved
    test_db.refresh(slot)
    assert slot.status.lower() == "reserved"

    # Cancel reservation
    service.cancel_reservation(res["reservation_id"])

    # Check slot status released back to available
    test_db.refresh(slot)
    assert slot.status.lower() == "available"


def test_validation_non_existent_slot(client):
    """Verify HTTP 404 if reserving non-existent slot."""
    response = client.post("/api/v1/reservations", json={
        "slot_id": 9999,
        "user_name": "Test User",
        "vehicle_number": "KA-01-1111"
    })
    assert response.status_code == 404
    err_msg = response.json().get("detail") or response.json().get("message", "")
    assert "does not exist" in err_msg


def test_validation_empty_user_name(client, test_db):
    """Verify HTTP 400 if user_name is empty."""
    slot = test_db.query(ParkingSlot).filter(ParkingSlot.status == "available").first()
    response = client.post("/api/v1/reservations", json={
        "slot_id": slot.id,
        "user_name": "   ",
        "vehicle_number": "KA-01-1111"
    })
    assert response.status_code == 400
    err_msg = response.json().get("detail") or response.json().get("message", "")
    assert "User name cannot be empty" in err_msg


def test_validation_empty_vehicle_number(client, test_db):
    """Verify HTTP 400 if vehicle_number is empty."""
    slot = test_db.query(ParkingSlot).filter(ParkingSlot.status == "available").first()
    response = client.post("/api/v1/reservations", json={
        "slot_id": slot.id,
        "user_name": "Valid User",
        "vehicle_number": ""
    })
    assert response.status_code == 422 or response.status_code == 400


def test_validation_slot_not_available(test_db):
    """Verify HTTP 400 if slot is already occupied or reserved."""
    slot = test_db.query(ParkingSlot).filter(ParkingSlot.status == "available").first()
    slot.status = "occupied"
    test_db.commit()

    service = ReservationService(test_db)
    payload = ReservationCreate(
        slot_id=slot.id,
        user_name="Test User",
        vehicle_number="KA-05-9999"
    )
    with pytest.raises(Exception) as exc_info:
        service.create_reservation(payload)
    assert "not available" in str(exc_info.value)


def test_api_full_crud_workflow(client, test_db):
    """Verify REST API endpoints: POST, GET, PUT /cancel, DELETE."""
    slot = test_db.query(ParkingSlot).filter(ParkingSlot.status == "available").first()

    # 1. POST /api/v1/reservations
    post_res = client.post("/api/v1/reservations", json={
        "slot_id": slot.id,
        "user_name": "Alice Green",
        "vehicle_number": "KA-04-MM-8888",
        "phone_number": "+91-9876543210"
    })
    assert post_res.status_code == 201
    res_data = post_res.json()
    res_id = res_data["reservation_id"]
    assert res_id.startswith("RES-")
    assert res_data["reservation_status"] == "ACTIVE"

    # 2. GET /api/v1/reservations/{reservation_id}
    get_res = client.get(f"/api/v1/reservations/{res_id}")
    assert get_res.status_code == 200
    assert get_res.json()["user_name"] == "Alice Green"

    # 3. GET /api/v1/reservations (List)
    list_res = client.get("/api/v1/reservations")
    assert list_res.status_code == 200
    assert len(list_res.json()) >= 1

    # 4. PUT /api/v1/reservations/{reservation_id}/cancel
    cancel_res = client.put(f"/api/v1/reservations/{res_id}/cancel")
    assert cancel_res.status_code == 200
    assert cancel_res.json()["status"] == "CANCELLED"

    # 5. DELETE /api/v1/reservations/{reservation_id}
    delete_res = client.delete(f"/api/v1/reservations/{res_id}")
    assert delete_res.status_code == 200
    assert delete_res.json()["status"] == "DELETED"
