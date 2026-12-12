"""
Pydantic Schemas for Parking Slots
Request and Response Data Transfer Objects (DTOs) for API validation.
"""

from pydantic import BaseModel, Field
from enum import Enum
from datetime import datetime
from typing import List, Optional


class SlotStatusEnum(str, Enum):
    AVAILABLE = "available"
    OCCUPIED = "occupied"
    RESERVED = "reserved"


class ParkingSlotBase(BaseModel):
    slot_number: str = Field(..., description="Unique slot identifier (e.g. '01', '02')")
    status: SlotStatusEnum = Field(default=SlotStatusEnum.AVAILABLE, description="Current slot status")
    x_coordinate: float = Field(..., description="X position percentage or pixel coordinate")
    y_coordinate: float = Field(..., description="Y position percentage or pixel coordinate")
    width: float = Field(..., description="Slot bounding box width")
    height: float = Field(..., description="Slot bounding box height")


class ParkingSlotCreate(ParkingSlotBase):
    pass


class ParkingSlotUpdate(BaseModel):
    status: SlotStatusEnum = Field(..., description="Updated slot status ('available', 'occupied', or 'reserved')")


class ParkingSlotResponse(ParkingSlotBase):
    id: int
    updated_at: datetime

    class Config:
        from_attributes = True


class ParkingSlotCoordinateUpdate(BaseModel):
    slot_number: str = Field(..., description="Slot number identifier (e.g., '01')")
    x_coordinate: float = Field(..., ge=0.0, le=100.0, description="X coordinate percentage")
    y_coordinate: float = Field(..., ge=0.0, le=100.0, description="Y coordinate percentage")
    width: float = Field(..., gt=0.0, le=100.0, description="Width percentage")
    height: float = Field(..., gt=0.0, le=100.0, description="Height percentage")


class ParkingSlotBulkCalibrateRequest(BaseModel):
    slots: List[ParkingSlotCoordinateUpdate] = Field(..., description="List of calibrated slot coordinates to save")


class ParkingSummaryResponse(BaseModel):
    total_slots: int = Field(..., description="Total number of parking slots")
    available_slots: int = Field(..., description="Count of available slots (Blue)")
    occupied_slots: int = Field(..., description="Count of occupied slots (Red)")
    reserved_slots: Optional[int] = Field(0, description="Count of reserved slots (Amber)")
    recommended_slot_number: Optional[str] = Field(None, description="Currently recommended best available slot ID")


class ParkingRecommendationResponse(BaseModel):
    recommended_slot_number: Optional[str] = Field(None, description="Recommended parking slot ID (e.g. '01')")
    strategy_used: str = Field(..., description="Guidance strategy name (nearest, sequential, zone_priority)")
    guidance_reason: str = Field(..., description="Human readable explanation for recommendation")
    x_coordinate: Optional[float] = Field(None, description="Recommended slot X percentage coordinate")
    y_coordinate: Optional[float] = Field(None, description="Recommended slot Y percentage coordinate")
    available_slots_count: int = Field(..., description="Total available slots count")
    total_slots_count: int = Field(..., description="Total facility slots count")

