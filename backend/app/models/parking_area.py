from datetime import datetime
from sqlalchemy import Column, Integer, String, DateTime, ForeignKey
from sqlalchemy.orm import relationship

from backend.app.database import Base


class ParkingArea(Base):
    __tablename__ = "parking_areas"

    id = Column(Integer, primary_key=True, index=True, autoincrement=True)
    admin_id = Column(Integer, ForeignKey("admins.id", ondelete="CASCADE"), nullable=True)
    name = Column(String(100), nullable=False)
    location = Column(String(255), nullable=False)
    total_slots = Column(Integer, nullable=False, default=0)
    camera_id = Column(String(50), nullable=False, default="CAM-01")
    camera_status = Column(String(20), nullable=False, default="online")
    map_image_url = Column(String(255), nullable=False, default="/static/images/parking_map.png")
    created_at = Column(DateTime, default=datetime.utcnow, nullable=False)

    # Relationships
    admin = relationship("Admin", back_populates="parking_areas")
    slots = relationship("ParkingSlot", back_populates="parking_area", cascade="all, delete-orphan")
    reports = relationship("Report", back_populates="parking_area", cascade="all, delete-orphan")
