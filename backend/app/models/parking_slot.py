"""
SQLAlchemy ORM Model for Parking Slots
Represents individual fixed parking spaces within the smart parking facility.
"""

from datetime import datetime
from sqlalchemy import Column, Integer, String, Float, DateTime, ForeignKey
from sqlalchemy.orm import relationship
from backend.app.database import Base


class ParkingSlot(Base):
    __tablename__ = "parking_slots"

    id = Column(Integer, primary_key=True, autoincrement=True, index=True)
    parking_area_id = Column(Integer, ForeignKey("parking_areas.id", ondelete="SET NULL"), nullable=True)
    slot_number = Column(String(10), unique=True, nullable=False, index=True) # "01", "02", ..., "50"
    status = Column(String(20), nullable=False, default="available", index=True) # "available", "occupied"
    x_coordinate = Column(Float, nullable=False)
    y_coordinate = Column(Float, nullable=False)
    width = Column(Float, nullable=False)
    height = Column(Float, nullable=False)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow, nullable=False)

    # Relationships for future scalability (reservations, parking_area)
    parking_area = relationship("ParkingArea", back_populates="slots")
    reservations = relationship("Reservation", back_populates="parking_slot", cascade="all, delete-orphan")

    def __repr__(self) -> str:
        return f"<ParkingSlot(slot_number='{self.slot_number}', status='{self.status}')>"
