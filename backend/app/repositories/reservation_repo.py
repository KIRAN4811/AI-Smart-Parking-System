from typing import List, Optional
from datetime import datetime
from sqlalchemy.orm import Session
from sqlalchemy import or_
from backend.app.models.reservation import Reservation
from backend.app.models.parking_slot import ParkingSlot


class ReservationRepository:
    """Data Access Repository for Reservations."""

    def __init__(self, db: Session):
        self.db = db

    def get_by_id(self, db_id: int) -> Optional[Reservation]:
        return self.db.query(Reservation).filter(Reservation.id == db_id).first()

    def get_by_reservation_id(self, reservation_id: str) -> Optional[Reservation]:
        return self.db.query(Reservation).filter(Reservation.reservation_id == reservation_id).first()

    def get_all(
        self,
        status_filter: Optional[str] = None,
        search_query: Optional[str] = None,
        sort_by: str = "created_at",
        order: str = "desc"
    ) -> List[Reservation]:
        query = self.db.query(Reservation).join(ParkingSlot, Reservation.parking_slot_id == ParkingSlot.id, isouter=True)

        if status_filter and status_filter.upper() != "ALL":
            query = query.filter(Reservation.status == status_filter.upper())

        if search_query:
            pattern = f"%{search_query.strip()}%"
            query = query.filter(
                or_(
                    Reservation.reservation_id.ilike(pattern),
                    Reservation.driver_name.ilike(pattern),
                    Reservation.vehicle_number.ilike(pattern),
                    ParkingSlot.slot_number.ilike(pattern)
                )
            )

        # Sorting logic
        sort_col = getattr(Reservation, sort_by, Reservation.created_at)
        if order.lower() == "asc":
            query = query.order_by(sort_col.asc())
        else:
            query = query.order_by(sort_col.desc())

        return query.all()

    def get_active_reservations(self) -> List[Reservation]:
        return self.db.query(Reservation).filter(
            Reservation.status.in_(["PENDING", "CONFIRMED", "ACTIVE"])
        ).all()

    def create(self, reservation: Reservation) -> Reservation:
        self.db.add(reservation)
        self.db.commit()
        self.db.refresh(reservation)
        return reservation

    def update_status(
        self,
        reservation_id: str,
        new_status: str,
        arrival_time: Optional[datetime] = None,
        exit_time: Optional[datetime] = None
    ) -> Optional[Reservation]:
        res = self.get_by_reservation_id(reservation_id)
        if not res:
            return None

        res.status = new_status.upper()
        if arrival_time:
            res.arrival_time = arrival_time
        if exit_time:
            res.exit_time = exit_time
        elif new_status.upper() in ["COMPLETED", "CANCELLED", "EXPIRED"] and not res.exit_time:
            res.exit_time = datetime.utcnow()

        self.db.commit()
        self.db.refresh(res)
        return res
