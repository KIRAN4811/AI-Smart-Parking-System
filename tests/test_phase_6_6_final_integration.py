import pytest
from fastapi.testclient import TestClient
from backend.app.main import app
from backend.app.database import SessionLocal
from backend.app.services.seed_service import seed_parking_database
from backend.app.models.parking_slot import ParkingSlot
from backend.app.models.reservation import Reservation

client = TestClient(app)

@pytest.fixture(autouse=True)
def setup_test_db():
    db = SessionLocal()
    seed_parking_database(db)
    yield db
    db.close()

def test_01_admin_authentication(setup_test_db):
    # Invalid login
    bad_login = client.post("/api/v1/auth/login", json={"username": "admin", "password": "wrongpassword"})
    assert bad_login.status_code == 401

    # Valid login
    good_login = client.post("/api/v1/auth/login", json={"username": "admin", "password": "admin123"})
    assert good_login.status_code == 200
    data = good_login.json()
    assert "access_token" in data
    token = data["access_token"]
    assert token is not None

    # Admin Logout
    logout_res = client.post("/api/v1/auth/logout")
    assert logout_res.status_code == 200

def test_02_admin_dashboard_metrics(setup_test_db):
    dash_res = client.get("/admin/dashboard")
    assert dash_res.status_code == 200

    stats_res = client.get("/api/v1/reports/stats")
    assert stats_res.status_code == 200
    stats = stats_res.json()

    assert stats["total_slots"] == 42
    avail = stats["available_slots"]
    occ = stats["occupied_slots"]
    resv = stats["reserved_slots"]
    assert avail + occ + resv == 42

def test_03_parking_management(setup_test_db):
    mgmt_res = client.get("/admin/parking-management")
    assert mgmt_res.status_code == 200

    slots_res = client.get("/api/parking-slots")
    assert slots_res.status_code == 200
    slots = slots_res.json()
    assert len(slots) == 42

    slot_numbers = [s["slot_number"] for s in slots]
    assert "01" in slot_numbers
    assert "42" in slot_numbers

def test_04_end_to_end_reservation_lifecycle_and_persistence(setup_test_db):
    db = setup_test_db
    avail_slot = db.query(ParkingSlot).filter(ParkingSlot.status == "available").first()
    assert avail_slot is not None
    slot_id = avail_slot.id

    # Reserve slot
    res = client.post("/api/v1/reservations", json={
        "slot_id": slot_id,
        "user_name": "Final E2E Driver",
        "vehicle_number": "E2E-FINAL",
        "phone_number": "9998887777"
    })
    assert res.status_code == 201
    res_data = res.json()
    reservation_id = res_data["reservation_id"]
    assert res_data["status"] == "ACTIVE"

    # Verify capacity accounting
    summary = client.get("/api/parking-summary").json()
    assert summary["total_slots"] == 42
    assert summary["available_slots"] + summary["occupied_slots"] + summary["reserved_slots"] == 42

    # Double reservation attempt on same slot fails
    dup_res = client.post("/api/v1/reservations", json={
        "slot_id": slot_id,
        "user_name": "Another Driver",
        "vehicle_number": "DUP-999"
    })
    assert dup_res.status_code in [400, 422]

    # Cancel reservation
    cancel_res = client.put(f"/api/v1/reservations/{reservation_id}/cancel")
    assert cancel_res.status_code == 200

def test_05_smart_recommendation_filtering(setup_test_db):
    db = setup_test_db
    # Initial recommendation
    rec1 = client.get("/api/parking-recommendation").json()
    assert rec1["recommended_slot_number"] is not None
    rec_slot_num = rec1["recommended_slot_number"]

    # Verify recommended slot is AVAILABLE in DB
    slot_obj = db.query(ParkingSlot).filter(ParkingSlot.slot_number == rec_slot_num).first()
    assert slot_obj.status == "available"

    # Reserve the recommended slot
    res = client.post("/api/v1/reservations", json={
        "slot_id": slot_obj.id,
        "user_name": "Rec Test Driver",
        "vehicle_number": "REC-100"
    })
    assert res.status_code == 201

    # Request new recommendation
    rec2 = client.get("/api/parking-recommendation").json()
    assert rec2["recommended_slot_number"] != rec_slot_num  # Must NOT recommend the newly reserved slot!

    # Verify new recommended slot is also AVAILABLE
    new_slot_obj = db.query(ParkingSlot).filter(ParkingSlot.slot_number == rec2["recommended_slot_number"]).first()
    assert new_slot_obj.status == "available"

def test_06_results_page_integration(setup_test_db):
    res_page = client.get("/results")
    assert res_page.status_code == 200

    summary = client.get("/api/parking-summary").json()
    assert summary["total_slots"] == 42

def test_07_reports_and_analytics_integrity(setup_test_db):
    reports_page = client.get("/admin/reports")
    assert reports_page.status_code == 200

    analytics = client.get("/api/v1/reports/analytics?period=daily").json()
    assert "status_distribution" in analytics
    assert "reservation_distribution" in analytics
    assert "slot_usage" in analytics

    csv_export = client.get("/api/v1/reports/export?format=csv")
    assert csv_export.status_code == 200
    assert "Reservation ID" in csv_export.text

def test_08_system_settings_persistence_and_validation(setup_test_db):
    settings_page = client.get("/admin/settings")
    assert settings_page.status_code == 200

    # Save setting
    put_res = client.put("/api/v1/settings", json={
        "confidence_threshold": 0.40,
        "recommendation_strategy": "nearest"
    })
    assert put_res.status_code == 200

    # Verify persistence
    get_res = client.get("/api/v1/settings").json()
    assert get_res["confidence_threshold"] == 0.40
    assert get_res["parking_capacity"] == 42

    # Validation rejection
    bad_res = client.put("/api/v1/settings", json={"confidence_threshold": 5.0})
    assert bad_res.status_code == 422

def test_09_database_consistency(setup_test_db):
    # Verify 42 slots in DB
    slots = client.get("/api/parking-slots").json()
    assert len(slots) == 42

def test_10_api_integration_all_endpoints(setup_test_db):
    endpoints = [
        "/api/parking-slots",
        "/api/parking-summary",
        "/api/parking-recommendation",
        "/api/v1/reports/stats",
        "/api/v1/reports/analytics",
        "/api/v1/reservations",
        "/api/v1/settings",
        "/parking-map",
        "/results",
        "/admin/dashboard",
        "/admin/parking-management",
        "/admin/reservations",
        "/admin/reports",
        "/admin/settings"
    ]
    for url in endpoints:
        res = client.get(url)
        assert res.status_code == 200

def test_11_user_and_admin_end_to_end_workflow(setup_test_db):
    # 1. User views parking map
    map_res = client.get("/parking-map")
    assert map_res.status_code == 200

    # 2. Get initial summary
    summary1 = client.get("/api/parking-summary").json()
    assert summary1["total_slots"] == 42

    # 3. User creates reservation
    rec = client.get("/api/parking-recommendation").json()
    slot_num = rec["recommended_slot_number"]
    slots = client.get("/api/parking-slots").json()
    target_slot = next(s for s in slots if s["slot_number"] == slot_num)

    res_post = client.post("/api/v1/reservations", json={
        "slot_id": target_slot["id"],
        "user_name": "Workflow User",
        "vehicle_number": "WF-888"
    })
    assert res_post.status_code == 201
    res_id = res_post.json()["reservation_id"]

    # 4. Admin opens dashboard and reservations page
    dash = client.get("/admin/dashboard")
    assert dash.status_code == 200

    res_list = client.get("/api/v1/reservations").json()
    found = any(r["reservation_id"] == res_id for r in res_list)
    assert found is True

    # 5. Admin cancels reservation
    cancel_res = client.put(f"/api/v1/reservations/{res_id}/cancel")
    assert cancel_res.status_code == 200

    # 6. Verify summary stats return to available
    summary2 = client.get("/api/parking-summary").json()
    assert summary2["total_slots"] == 42
    assert summary2["available_slots"] + summary2["occupied_slots"] + summary2["reserved_slots"] == 42
