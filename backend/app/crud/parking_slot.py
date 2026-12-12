"""
CRUD Operations / Repository Layer for Parking Slots
Handles direct database interactions using SQLAlchemy ORM.
"""

from sqlalchemy.orm import Session
from sqlalchemy import func
from typing import List, Optional, Dict
from datetime import datetime

from backend.app.models.parking_slot import ParkingSlot
from backend.app.schemas.parking_slot import SlotStatusEnum


def get_all_parking_slots(db: Session) -> List[ParkingSlot]:
    """
    Retrieves all parking slots from database ordered by slot_number.
    """
    return db.query(ParkingSlot).order_by(ParkingSlot.slot_number.asc()).all()


def get_parking_slot_by_number(db: Session, slot_number: str) -> Optional[ParkingSlot]:
    """
    Retrieves a specific parking slot by its slot_number (e.g., '01').
    """
    formatted_number = str(slot_number).zfill(2)
    return db.query(ParkingSlot).filter(ParkingSlot.slot_number == formatted_number).first()


def update_parking_slot_status(db: Session, slot_number: str, status: str) -> Optional[ParkingSlot]:
    """
    Updates the status of a parking slot by slot_number.
    Returns the updated ParkingSlot model or None if not found.
    """
    formatted_number = str(slot_number).zfill(2)
    slot = db.query(ParkingSlot).filter(ParkingSlot.slot_number == formatted_number).first()
    
    if not slot:
        return None

    slot.status = status.lower()
    slot.updated_at = datetime.utcnow()
    db.commit()
    db.refresh(slot)
    return slot


def get_parking_summary(db: Session) -> Dict[str, int]:
    """
    Calculates total, available, occupied, and reserved slot statistics.
    State hierarchy: OCCUPIED > RESERVED > AVAILABLE.
    Total: Available + Occupied + Reserved = Total Slots.
    """
    active_res_slots = set()
    try:
        from backend.app.models.reservation import Reservation
        from backend.app.repositories.setting_repo import SettingRepository
        cur_session = SettingRepository(db).get_all_as_dict().get("current_session_id", "default_session")
        active_res = db.query(Reservation).filter(
            Reservation.status == "ACTIVE",
            Reservation.session_id == cur_session
        ).all()
        for r in active_res:
            if r.parking_slot:
                active_res_slots.add(r.parking_slot.slot_number)
    except Exception:
        pass

    all_slots = db.query(ParkingSlot).all()
    total = len(all_slots)
    
    occupied = 0
    reserved = 0
    available = 0

    for s in all_slots:
        st = (s.status or "").lower()
        if st == "occupied":
            occupied += 1
        elif st == "reserved" or s.slot_number in active_res_slots:
            reserved += 1
        else:
            available += 1

    return {
        "total_slots": total,
        "available_slots": available,
        "occupied_slots": occupied,
        "reserved_slots": reserved
    }


def update_parking_slot_coordinates(
    db: Session,
    slot_number: str,
    x_coordinate: float,
    y_coordinate: float,
    width: float,
    height: float
) -> Optional[ParkingSlot]:
    """
    Updates the coordinates of a specific parking slot by slot_number.
    """
    try:
        formatted_number = str(slot_number).zfill(2)
        slot = db.query(ParkingSlot).filter(ParkingSlot.slot_number == formatted_number).first()
        
        if not slot:
            return None

        slot.x_coordinate = x_coordinate
        slot.y_coordinate = y_coordinate
        slot.width = width
        slot.height = height
        slot.updated_at = datetime.utcnow()
        db.commit()
        db.refresh(slot)
        return slot
    except Exception as exc:
        db.rollback()
        raise exc


def bulk_calibrate_parking_slots(db: Session, slots_data: List[Dict]):
    """
    Saves bulk calibrated slot coordinates into SQLite database.
    Creates new slots if they do not exist, or updates existing slot coordinates.
    Deletes slots that are missing from the calibration dataset.
    Uses explicit transaction rollback on error.
    Returns (updated_slots, updated_count, inserted_count, deleted_count).
    """
    try:
        updated_slots = []
        now = datetime.utcnow()

        submitted_numbers = {str(data["slot_number"]).zfill(2) for data in slots_data}
        existing_db_slots = db.query(ParkingSlot).all()

        updated_count = 0
        inserted_count = 0
        deleted_count = 0

        # Remove deleted slots not present in submission
        for existing_slot in existing_db_slots:
            if existing_slot.slot_number not in submitted_numbers:
                db.delete(existing_slot)
                deleted_count += 1

        for data in slots_data:
            formatted_number = str(data["slot_number"]).zfill(2)
            slot = db.query(ParkingSlot).filter(ParkingSlot.slot_number == formatted_number).first()

            if slot:
                slot.x_coordinate = float(data["x_coordinate"])
                slot.y_coordinate = float(data["y_coordinate"])
                slot.width = float(data["width"])
                slot.height = float(data["height"])
                if "status" in data and data["status"]:
                    slot.status = str(data["status"]).lower()
                slot.updated_at = now
                updated_count += 1
            else:
                slot = ParkingSlot(
                    slot_number=formatted_number,
                    status=str(data.get("status", "available")).lower(),
                    x_coordinate=float(data["x_coordinate"]),
                    y_coordinate=float(data["y_coordinate"]),
                    width=float(data["width"]),
                    height=float(data["height"]),
                    updated_at=now
                )
                db.add(slot)
                inserted_count += 1
            
            updated_slots.append(slot)

        db.commit()
        for slot in updated_slots:
            db.refresh(slot)

        return updated_slots, updated_count, inserted_count, deleted_count
    except Exception as exc:
        db.rollback()
        raise exc



def seed_parking_slots_bulk(db: Session, slots_list: List[Dict]) -> int:
    """
    Idempotent bulk seed function. Populates initial 50 parking slots if DB is uninitialized.
    Preserves user calibrated coordinates for existing slots.
    """
    try:
        existing_slots = {slot.slot_number: slot for slot in db.query(ParkingSlot).all()}
        inserted_count = 0

        for data in slots_list:
            formatted_num = str(data["slot_number"]).zfill(2)
            if formatted_num not in existing_slots:
                slot = ParkingSlot(
                    slot_number=formatted_num,
                    status=data.get("status", "available"),
                    x_coordinate=float(data["x_coordinate"]),
                    y_coordinate=float(data["y_coordinate"]),
                    width=float(data["width"]),
                    height=float(data["height"])
                )
                db.add(slot)
                inserted_count += 1
        
        if inserted_count > 0:
            db.commit()

        return inserted_count
    except Exception as exc:
        db.rollback()
        raise exc


def bulk_update_slot_statuses(db: Session, status_map: Dict[str, str]) -> List[ParkingSlot]:
    """
    Batch updates occupancy status ('available' or 'occupied') for slots in SQLite.
    Leaves coordinates intact.
    """
    updated_slots = []
    now = datetime.utcnow()
    all_slots = db.query(ParkingSlot).all()
    slots_by_num = {slot.slot_number: slot for slot in all_slots}

    for slot_num_key, new_status in status_map.items():
        formatted_num = str(slot_num_key).zfill(2)
        slot = slots_by_num.get(formatted_num)
        if slot:
            slot.status = str(new_status).lower()
            slot.updated_at = now
            updated_slots.append(slot)

    db.commit()
    for s in updated_slots:
        db.refresh(s)

    return updated_slots





