from pydantic import BaseModel, Field
from enum import Enum
from typing import List, Optional


class SlotStatusEnum(str, Enum):
    AVAILABLE = "available"
    OCCUPIED = "occupied"
    RESERVED = "reserved"
    MAINTENANCE = "maintenance"


class ParkingSlotSchema(BaseModel):
    slot_id: str = Field(..., description="Unique identifier for the parking slot (e.g., P001)")
    slot_name: str = Field(..., description="Human-readable slot name (e.g., Slot A-101)")
    x_coordinate: int = Field(..., description="X pixel position on camera frame")
    y_coordinate: int = Field(..., description="Y pixel position on camera frame")
    width: int = Field(..., description="Bounding box width in pixels")
    height: int = Field(..., description="Bounding box height in pixels")
    status: SlotStatusEnum = Field(default=SlotStatusEnum.AVAILABLE, description="Current slot status")


class ParkingMapSchema(BaseModel):
    map_id: str = Field(..., description="Unique identifier for the fixed parking map")
    area_name: str = Field(..., description="Name of the parking area or zone")
    total_slots: int = Field(..., description="Total number of defined parking slots")
    image_width: int = Field(..., description="Width of the reference camera image frame")
    image_height: int = Field(..., description="Height of the reference camera image frame")
    slots: List[ParkingSlotSchema] = Field(default_factory=list, description="List of defined parking slots")
