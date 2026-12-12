"""
CRUD Operations for Reservation Module (Phase 5.1 Backend Foundation)
"""

from typing import List, Optional
from datetime import datetime
from sqlalchemy.orm import Session

from backend.app.models.reservation import Reservation
from backend.app.models.parking_slot import ParkingSlot


def generate_unique_reservation_id(db: Session) -> str:
    """
    Automatically generate unique human-readable IDs formatted as: RES-000001, RES-000002, etc.
    """
    total_count = db.query(Reservation).count()
    counter = total_count + 1

    while True:
        candidate_id = f"RES-{counter:06d}"
        existing = db.query(Reservation).filter(Reservation.reservation_id == candidate_id).first()
        if not existing:
            return candidate_id
        counter += 1


def create_reservation(
    db: Session,
    parking_slot_id: int,
    user_name: str,
    vehicle_number: str,
    phone_number: Optional[str] = None,
    reservation_date: Optional[datetime] = None,
    reservation_start_time: Optional[datetime] = None,
    duration_minutes: int = 60,
    session_id: Optional[str] = None
) -> Reservation:
    """
    Create a new reservation record in the database.
    """
    res_id = generate_unique_reservation_id(db)
    now = datetime.utcnow()
    start = reservation_start_time or now
    res_date = reservation_date or start

    if not session_id:
        from backend.app.repositories.setting_repo import SettingRepository
        try:
            settings_dict = SettingRepository(db).get_all_as_dict()
            session_id = settings_dict.get("current_session_id", "default_session")
        except Exception:
            session_id = "default_session"

    reservation = Reservation(
        reservation_id=res_id,
        parking_slot_id=parking_slot_id,
        driver_name=user_name.strip(),
        vehicle_number=vehicle_number.strip(),
        phone_number=phone_number.strip() if phone_number else None,
        reservation_date=res_date,
        start_time=start,
        expiry_time=start,
        status="ACTIVE",
        session_id=session_id,
        created_at=now,
        updated_at=now
    )

    db.add(reservation)
    db.commit()
    db.refresh(reservation)
    return reservation


def get_reservation(db: Session, reservation_id: str) -> Optional[Reservation]:
    """
    Fetch a single reservation by unique reservation_id (e.g. 'RES-000001') or numeric database primary key ID.
    """
    if str(reservation_id).isdigit():
        res_by_id = db.query(Reservation).filter(Reservation.id == int(reservation_id)).first()
        if res_by_id:
            return res_by_id

    return db.query(Reservation).filter(Reservation.reservation_id == str(reservation_id)).first()


def get_all_reservations(
    db: Session,
    skip: int = 0,
    limit: int = 100,
    status_filter: Optional[str] = None,
    search_query: Optional[str] = None,
    current_session_only: bool = False,
    session_id: Optional[str] = None
) -> List[Reservation]:
    """
    Return reservation records from the database.
    If current_session_only is True, filters to reservations for the current parking detection session.
    """
    query = db.query(Reservation)

    if status_filter and status_filter.upper() != "ALL":
        query = query.filter(Reservation.status == status_filter.upper())

    if current_session_only or session_id is not None:
        target_session = session_id
        if target_session is None:
            from backend.app.repositories.setting_repo import SettingRepository
            try:
                settings_dict = SettingRepository(db).get_all_as_dict()
                target_session = settings_dict.get("current_session_id", "default_session")
            except Exception:
                target_session = "default_session"
        
        query = query.filter(Reservation.session_id == target_session)

    if search_query:
        term = f"%{search_query}%"
        query = query.filter(
            (Reservation.reservation_id.ilike(term)) |
            (Reservation.driver_name.ilike(term)) |
            (Reservation.vehicle_number.ilike(term)) |
            (Reservation.phone_number.ilike(term))
        )

    return query.order_by(Reservation.id.desc()).offset(skip).limit(limit).all()


def cancel_reservation(db: Session, reservation_id: str) -> Optional[Reservation]:
    """
    Cancel an existing reservation and set status to CANCELLED.
    """
    res = get_reservation(db, reservation_id)
    if not res:
        return None

    res.status = "CANCELLED"
    res.updated_at = datetime.utcnow()

    # Release parking slot if reserved (do not overwrite camera-detected occupied slots)
    if res.parking_slot and res.parking_slot.status.lower() == "reserved":
        res.parking_slot.status = "available"
        res.parking_slot.updated_at = datetime.utcnow()

    db.commit()
    db.refresh(res)
    return res


def delete_reservation(db: Session, reservation_id: str) -> bool:
    """
    Delete a reservation record from the database.
    """
    res = get_reservation(db, reservation_id)
    if not res:
        return False

    # Release slot if currently reserved (do not overwrite camera-detected occupied slots)
    if res.parking_slot and res.parking_slot.status.lower() == "reserved":
        res.parking_slot.status = "available"
        res.parking_slot.updated_at = datetime.utcnow()

    db.delete(res)
    db.commit()
    return True
