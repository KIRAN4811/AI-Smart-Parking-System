"""
SQLAlchemy ORM Model for Parking Reservations (Phase 5.1 Backend Foundation)
"""

from datetime import datetime
from sqlalchemy import Column, Integer, String, DateTime, ForeignKey
from sqlalchemy.orm import relationship, synonym

from backend.app.database import Base


class Reservation(Base):
    __tablename__ = "reservations"

    id = Column(Integer, primary_key=True, index=True, autoincrement=True)
    reservation_id = Column(String(36), unique=True, nullable=False, index=True)
    parking_slot_id = Column(Integer, ForeignKey("parking_slots.id", ondelete="CASCADE"), nullable=False, index=True)
    driver_name = Column(String(100), nullable=True)
    vehicle_number = Column(String(50), nullable=True)
    phone_number = Column(String(30), nullable=True)
    reservation_date = Column(DateTime, nullable=True, default=datetime.utcnow)
    start_time = Column(DateTime, nullable=False, default=datetime.utcnow)
    expiry_time = Column(DateTime, nullable=True)
    arrival_time = Column(DateTime, nullable=True)
    exit_time = Column(DateTime, nullable=True)
    status = Column(String(20), nullable=False, default="ACTIVE", index=True)  # ACTIVE, CANCELLED, COMPLETED, PENDING, CONFIRMED, EXPIRED
    session_id = Column(String(50), nullable=True, index=True)
    created_at = Column(DateTime, default=datetime.utcnow, nullable=False)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow, nullable=False)

    # Relationships
    parking_slot = relationship("ParkingSlot", back_populates="reservations")

    # Property Aliases for Phase 5.1 Field Compatibility
    @property
    def slot_id(self) -> int:
        return self.parking_slot_id

    @slot_id.setter
    def slot_id(self, value: int):
        self.parking_slot_id = value

    @property
    def user_name(self) -> str:
        return self.driver_name or ""

    @user_name.setter
    def user_name(self, value: str):
        self.driver_name = value

    @property
    def reservation_status(self) -> str:
        return self.status

    @reservation_status.setter
    def reservation_status(self, value: str):
        self.status = value

    @property
    def reservation_start_time(self) -> datetime:
        return self.start_time

    @reservation_start_time.setter
    def reservation_start_time(self, value: datetime):
        self.start_time = value

    def __repr__(self) -> str:
        return f"<Reservation(reservation_id='{self.reservation_id}', slot_id={self.parking_slot_id}, status='{self.status}')>"
