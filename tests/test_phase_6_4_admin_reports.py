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

def test_phase_6_4_admin_reports_page_rendering(setup_test_db):
    res = client.get("/admin/reports")
    assert res.status_code == 200
    assert "Occupancy Reports" in res.text
    assert 'id="stat-total-slots"' in res.text
    assert 'id="occupancyTrendChart"' in res.text
    assert 'id="statusDistributionChart"' in res.text

def test_phase_6_4_stats_and_capacity_verification(setup_test_db):
    res = client.get("/api/v1/reports/stats")
    assert res.status_code == 200
    stats = res.json()

    assert stats["total_slots"] == 42
    avail = stats["available_slots"]
    occ = stats["occupied_slots"]
    resv = stats["reserved_slots"]
    assert avail + occ + resv == 42

def test_phase_6_4_analytics_data_structures(setup_test_db):
    res = client.get("/api/v1/reports/analytics?period=daily")
    assert res.status_code == 200
    data = res.json()

    assert "status_distribution" in data
    assert "reservation_distribution" in data
    assert "slot_usage" in data
    assert data["status_distribution"]["available"] + data["status_distribution"]["occupied"] + data["status_distribution"]["reserved"] == 42

def test_phase_6_4_export_reports(setup_test_db):
    # CSV Export test
    csv_res = client.get("/api/v1/reports/export?format=csv")
    assert csv_res.status_code == 200
    assert "text/csv" in csv_res.headers["content-type"]
    assert "Reservation ID" in csv_res.text

    # JSON Export test
    json_res = client.get("/api/v1/reports/export?format=json")
    assert json_res.status_code == 200
    assert "application/json" in json_res.headers["content-type"]

def test_phase_6_4_reservation_cycle_stats_reflection(setup_test_db):
    db = setup_test_db

    # Create a reservation
    slot = db.query(ParkingSlot).filter(ParkingSlot.status == "available").first()
    assert slot is not None

    res = client.post("/api/v1/reservations", json={
        "slot_id": slot.id,
        "user_name": "Phase 6.4 Analytics Driver",
        "vehicle_number": "P64-ANALYTICS",
        "phone_number": "5559990000"
    })
    assert res.status_code == 201
    res_id = res.json()["reservation_id"]

    # Verify stats update
    stats1 = client.get("/api/v1/reports/stats").json()
    assert stats1["reserved_slots"] >= 1
    assert stats1["available_slots"] + stats1["occupied_slots"] + stats1["reserved_slots"] == 42

    # Cancel reservation
    cancel_res = client.put(f"/api/v1/reservations/{res_id}/cancel")
    assert cancel_res.status_code == 200

    # Verify stats reflect cancellation
    stats2 = client.get("/api/v1/reports/stats").json()
    assert stats2["cancelled_reservations"] >= 1
    assert stats2["available_slots"] + stats2["occupied_slots"] + stats2["reserved_slots"] == 42

def test_phase_6_4_user_portal_isolation(setup_test_db):
    res_map = client.get("/parking-map")
    assert res_map.status_code == 200
