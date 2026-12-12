"""
Pydantic Schemas for Multi-Camera & Multi-Parking Zone Support
Request and Response DTOs for Parking Areas (Zones) and Camera Status.
"""

from pydantic import BaseModel, Field
from typing import Optional, List
from datetime import datetime


class ParkingAreaBase(BaseModel):
    name: str = Field(..., description="Parking Zone Name (e.g. 'Zone A - Main Lot')")
    location: str = Field(..., description="Facility Zone Location")
    total_slots: int = Field(default=0, description="Total capacity slots in this zone")
    camera_id: str = Field(default="CAM-01", description="Assigned Camera Device ID")
    camera_status: str = Field(default="online", description="Live Camera Status (online/offline)")
    map_image_url: str = Field(default="/static/images/parking_map.png", description="Map background image URL")


class ParkingAreaCreate(ParkingAreaBase):
    pass


class ParkingAreaUpdate(BaseModel):
    name: Optional[str] = None
    location: Optional[str] = None
    total_slots: Optional[int] = None
    camera_id: Optional[str] = None
    camera_status: Optional[str] = None
    map_image_url: Optional[str] = None


class ParkingAreaResponse(ParkingAreaBase):
    id: int = Field(..., description="Unique Zone ID")
    created_at: datetime

    class Config:
        from_attributes = True


class ZoneSummaryResponse(BaseModel):
    zone_id: int = Field(..., description="Unique Zone ID")
    zone_name: str = Field(..., description="Parking Zone Name")
    camera_id: str = Field(..., description="Camera Device ID")
    camera_status: str = Field(..., description="Live Camera Status")
    total_slots: int = Field(..., description="Total slots in zone")
    available_slots: int = Field(..., description="Available slots in zone")
    occupied_slots: int = Field(..., description="Occupied slots in zone")
    recommended_slot_number: Optional[str] = Field(None, description="Best available slot ID in zone")
