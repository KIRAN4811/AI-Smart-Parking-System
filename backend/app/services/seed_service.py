"""
Database Seeding Service for Fixed Parking Map, System Settings & Initial Reservations
Idempotent script to populate 50 parking slots, default system settings, and sample reservations on application startup.
"""

import logging
from datetime import datetime, timedelta
from sqlalchemy.orm import Session
from backend.app.crud.parking_slot import seed_parking_slots_bulk
from backend.app.repositories.setting_repo import SettingRepository
from backend.app.models.reservation import Reservation
from backend.app.models.parking_slot import ParkingSlot

logger = logging.getLogger(__name__)


def generate_50_slots_seed_data():
    """
    Generates exact recalibrated coordinate specifications for all 50 slots.
    Resolution: 1536 x 1024 (3:2 aspect ratio).
    Initial status for all slots is 'available' (Blue).
    """
    col_x_starts_pct = [19.34, 25.64, 31.94, 38.24, 44.54, 50.84, 57.14, 63.44, 69.74, 76.04]
    col_w_pct = 6.302

    right_col_x_pct = 86.33
    right_col_w_pct = 10.156
    right_row_y_pcts = [12.11 + i * 7.93 for i in range(10)]
    right_row_h_pct = 7.93

    slots = []

    # 01-10: Top Row
    for idx, x in enumerate(col_x_starts_pct):
        slot_num = f"{idx + 1:02d}"
        slots.append({
            "slot_number": slot_num,
            "status": "available",
            "x_coordinate": round(x, 3),
            "y_coordinate": 3.32,
            "width": col_w_pct,
            "height": 15.625
        })

    # 11-20: Right Vertical Row
    for idx, y in enumerate(right_row_y_pcts):
        slot_num = f"{idx + 11:02d}"
        slots.append({
            "slot_number": slot_num,
            "status": "available",
            "x_coordinate": right_col_x_pct,
            "y_coordinate": round(y, 3),
            "width": right_col_w_pct,
            "height": right_row_h_pct
        })

    # 21-30: Middle Upper Row
    for idx, x in enumerate(col_x_starts_pct):
        slot_num = f"{idx + 21:02d}"
        slots.append({
            "slot_number": slot_num,
            "status": "available",
            "x_coordinate": round(x, 3),
            "y_coordinate": 30.47,
            "width": col_w_pct,
            "height": 14.0625
        })

    # 31-40: Middle Lower Row
    for idx, x in enumerate(col_x_starts_pct):
        slot_num = f"{idx + 31:02d}"
        slots.append({
            "slot_number": slot_num,
            "status": "available",
            "x_coordinate": round(x, 3),
            "y_coordinate": 50.39,
            "width": col_w_pct,
            "height": 14.0625
        })

    # 41-50: Bottom Row
    for idx in range(10):
        slot_num = 50 - idx
        slot_str = f"{slot_num:02d}"
        x = col_x_starts_pct[idx]
        slots.append({
            "slot_number": slot_str,
            "status": "available",
            "x_coordinate": round(x, 3),
            "y_coordinate": 75.39,
            "width": col_w_pct,
            "height": 15.82
        })

    return slots


def seed_sample_reservations(db: Session):
    """
    Seeds initial sample reservations if none exist.
    """
    if db.query(Reservation).count() > 0:
        return

    slots = db.query(ParkingSlot).all()
    if not slots:
        return

    now = datetime.utcnow()
    samples = [
        {
            "reservation_id": "RES-8F92A",
            "parking_slot_id": slots[0].id,
            "driver_name": "Dr. Ramesh Kumar",
            "vehicle_number": "AP-35-AX-4821",
            "start_time": now - timedelta(minutes=45),
            "expiry_time": now + timedelta(minutes=75),
            "arrival_time": now - timedelta(minutes=40),
            "status": "CONFIRMED"
        },
        {
            "reservation_id": "RES-3B19C",
            "parking_slot_id": slots[1].id,
            "driver_name": "Sita Sharma",
            "vehicle_number": "TS-09-EV-1029",
            "start_time": now - timedelta(minutes=120),
            "expiry_time": now - timedelta(minutes=30),
            "arrival_time": now - timedelta(minutes=115),
            "exit_time": now - timedelta(minutes=30),
            "status": "COMPLETED"
        },
        {
            "reservation_id": "RES-9A74E",
            "parking_slot_id": slots[2].id,
            "driver_name": "Vikram Varma",
            "vehicle_number": "KA-04-MH-9988",
            "start_time": now + timedelta(minutes=15),
            "expiry_time": now + timedelta(minutes=135),
            "arrival_time": None,
            "status": "PENDING"
        },
        {
            "reservation_id": "RES-4D21F",
            "parking_slot_id": slots[3].id,
            "driver_name": "Ananya Reddy",
            "vehicle_number": "AP-39-CB-5544",
            "start_time": now - timedelta(hours=3),
            "expiry_time": now - timedelta(hours=1),
            "arrival_time": None,
            "exit_time": now - timedelta(hours=1),
            "status": "CANCELLED"
        },
        {
            "reservation_id": "RES-7E88K",
            "parking_slot_id": slots[4].id,
            "driver_name": "Kiran Teja",
            "vehicle_number": "AP-31-DS-7711",
            "start_time": now - timedelta(hours=5),
            "expiry_time": now - timedelta(hours=3),
            "arrival_time": None,
            "exit_time": now - timedelta(hours=3),
            "status": "EXPIRED"
        }
    ]

    for data in samples:
        res = Reservation(**data, created_at=data["start_time"])
        db.add(res)
    db.commit()
    logger.info("Sample reservation records seeded successfully.")


from backend.app.models.parking_area import ParkingArea


from backend.app.models.admin import Admin


def seed_parking_areas(db: Session):
    """
    Idempotently seeds Zone A (Main Lot - CAM-01) and Zone B (VIP Lot - CAM-02).
    """
    admin = db.query(Admin).first()
    if not admin:
        admin = Admin(
            username="admin",
            email="admin@smartparking.com",
            password_hash="hashed_admin123",
            full_name="System Administrator"
        )
        db.add(admin)
        db.commit()
        db.refresh(admin)

    area1 = db.query(ParkingArea).filter(ParkingArea.id == 1).first()
    if not area1:
        area1 = ParkingArea(
            id=1,
            admin_id=admin.id,
            name="Zone A - Main Lot",
            location="Ground Floor Main Entrance",
            total_slots=42,
            camera_id="CAM-01",
            camera_status="online",
            map_image_url="/static/images/parking_map.png"
        )
        db.add(area1)
    else:
        area1.total_slots = 42

    area2 = db.query(ParkingArea).filter(ParkingArea.id == 2).first()
    if not area2:
        area2 = ParkingArea(
            id=2,
            admin_id=admin.id,
            name="Zone B - VIP Lot",
            location="North Executive Entrance",
            total_slots=10,
            camera_id="CAM-02",
            camera_status="online",
            map_image_url="/static/images/parking_map.png"
        )
        db.add(area2)

    db.commit()
    logger.info("Parking Areas (Zone A & Zone B) seeded successfully.")


def _seed_default_slots(db: Session):
    seed_data = generate_50_slots_seed_data()
    for item in seed_data:
        item["parking_area_id"] = 1

    inserted_count = seed_parking_slots_bulk(db, seed_data)
    if inserted_count > 0:
        logger.info(f"Database Seeding Complete: Successfully seeded {inserted_count} parking slots into SQLite database.")


def seed_parking_database(db: Session):
    """
    Executes idempotent seeding of parking zones, parking slots, system settings, and initial sample reservations.
    If slot_coordinates.json exists, synchronizes calibrated slots into SQLite database.
    Otherwise seeds default 50 parking slots.
    """
    try:
        seed_parking_areas(db)

        from pathlib import Path
        calib_file = Path("slot_coordinates.json")
        if calib_file.exists():
            from calibration.storage import CalibrationStorage
            from calibration.db_sync import sync_calibration_to_db
            storage = CalibrationStorage(json_path=calib_file)
            data = storage.load()
            if data and data.slots:
                logger.info(f"Found calibrated slot_coordinates.json with {len(data.slots)} slots. Synchronizing with database.")
                sync_calibration_to_db(data)
            else:
                _seed_default_slots(db)
        else:
            _seed_default_slots(db)

        # Link unassigned slots to Zone A
        db.query(ParkingSlot).filter(ParkingSlot.parking_area_id.is_(None)).update({"parking_area_id": 1})
        db.commit()

        # Seed default settings & reservations
        setting_repo = SettingRepository(db)
        setting_repo.seed_defaults_if_empty()
        seed_sample_reservations(db)

    except Exception as exc:
        logger.error(f"Error seeding database: {exc}")
        db.rollback()
        raise exc

