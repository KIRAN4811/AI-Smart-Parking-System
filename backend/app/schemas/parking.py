from pydantic import BaseModel
from datetime import datetime
from typing import Optional, List, Dict, Any


class ParkingSlotBase(BaseModel):
    slot_number: str
    status: str = "AVAILABLE"
    coordinates: Optional[str] = None


class ParkingSlotCreate(ParkingSlotBase):
    parking_area_id: int


class ParkingSlotUpdate(BaseModel):
    status: Optional[str] = None
    coordinates: Optional[str] = None


class ParkingSlotOut(ParkingSlotBase):
    id: int
    parking_area_id: int
    created_at: datetime

    class Config:
        from_attributes = True


class ParkingAreaBase(BaseModel):
    name: str
    location: str
    total_slots: int = 0


class ParkingAreaCreate(ParkingAreaBase):
    admin_id: int


class ParkingAreaOut(ParkingAreaBase):
    id: int
    admin_id: int
    created_at: datetime
    slots: List[ParkingSlotOut] = []

    class Config:
        from_attributes = True


class SlotStatusSync(BaseModel):
    slot_id: int
    status: str


class SyncParkingStatusRequest(BaseModel):
    area_id: int
    slot_updates: List[SlotStatusSync]
