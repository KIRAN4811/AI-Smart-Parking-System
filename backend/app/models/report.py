from datetime import datetime
from sqlalchemy import Column, Integer, Float, DateTime, ForeignKey
from sqlalchemy.orm import relationship

from backend.app.database import Base


class Report(Base):
    __tablename__ = "reports"

    id = Column(Integer, primary_key=True, index=True, autoincrement=True)
    parking_area_id = Column(Integer, ForeignKey("parking_areas.id", ondelete="CASCADE"), nullable=False, index=True)
    available_slots = Column(Integer, nullable=False)
    occupied_slots = Column(Integer, nullable=False)
    occupancy_percentage = Column(Float, nullable=False)
    generated_at = Column(DateTime, default=datetime.utcnow, nullable=False, index=True)

    # Relationships
    parking_area = relationship("ParkingArea", back_populates="reports")
