"""
Pydantic Schemas for Reservation Module (Phase 5.1 Backend Foundation)
"""

import re
from pydantic import BaseModel, Field, model_validator, field_validator
from datetime import datetime
from typing import Optional
from enum import Enum

VEHICLE_NUMBER_REGEX = re.compile(r"^(?:[A-Z]{2} [0-9]{2} [A-Z]{2} [0-9]{4}|[A-Z]{2}[0-9]{2}[A-Z]{2}[0-9]{4})$")
MOBILE_NUMBER_REGEX = re.compile(r"^[0-9]{10}$")


class ReservationStatusEnum(str, Enum):
    ACTIVE = "ACTIVE"
    CANCELLED = "CANCELLED"
    COMPLETED = "COMPLETED"
    PENDING = "PENDING"
    CONFIRMED = "CONFIRMED"
    EXPIRED = "EXPIRED"


class ReservationCreate(BaseModel):
    slot_id: Optional[int] = Field(None, description="ID of the parking slot")
    parking_slot_id: Optional[int] = Field(None, description="Alias for slot_id")
    user_name: Optional[str] = Field(None, description="Name of the user reserving the slot")
    driver_name: Optional[str] = Field(None, description="Alias for user_name")
    vehicle_number: str = Field(..., description="Vehicle registration plate number")
    phone_number: Optional[str] = Field(None, description="Contact phone number")
    reservation_date: Optional[datetime] = Field(default_factory=datetime.utcnow)
    reservation_start_time: Optional[datetime] = Field(default_factory=datetime.utcnow)
    duration_minutes: Optional[int] = 60
    session_id: Optional[str] = Field(None, description="Optional parking session identifier")

    @model_validator(mode='before')
    @classmethod
    def sync_aliases(cls, data: dict) -> dict:
        if isinstance(data, dict):
            # Sync slot_id <-> parking_slot_id
            if data.get("slot_id") is not None and data.get("parking_slot_id") is None:
                data["parking_slot_id"] = data["slot_id"]
            elif data.get("parking_slot_id") is not None and data.get("slot_id") is None:
                data["slot_id"] = data["parking_slot_id"]

            # Sync user_name <-> driver_name
            if data.get("user_name") is not None and data.get("driver_name") is None:
                data["driver_name"] = data["user_name"]
            elif data.get("driver_name") is not None and data.get("user_name") is None:
                data["user_name"] = data["driver_name"]

            # Automatically convert vehicle_number to uppercase
            if data.get("vehicle_number") is not None and isinstance(data.get("vehicle_number"), str):
                data["vehicle_number"] = data["vehicle_number"].strip().upper()

        return data

    @field_validator("vehicle_number")
    @classmethod
    def validate_vehicle_number(cls, v: str) -> str:
        if not v or not isinstance(v, str):
            raise ValueError("Vehicle number cannot be empty.")
        v_upper = v.strip().upper()
        if not VEHICLE_NUMBER_REGEX.match(v_upper):
            raise ValueError(
                "Invalid vehicle number format. Required format: AA NN AA NNNN with optional spaces (e.g., AP 39 AB 1234 or AP39AB1234)."
            )
        return v_upper

    @field_validator("phone_number")
    @classmethod
    def validate_phone_number(cls, v: Optional[str]) -> Optional[str]:
        if v is not None:
            if not isinstance(v, str) or not MOBILE_NUMBER_REGEX.match(v):
                raise ValueError("Mobile number must contain exactly 10 digits.")
        return v


class ReservationResponse(BaseModel):
    id: int
    reservation_id: str
    slot_id: int
    parking_slot_id: Optional[int] = None
    slot_number: Optional[str] = None
    user_name: str
    driver_name: Optional[str] = None
    vehicle_number: str
    phone_number: Optional[str] = None
    reservation_date: Optional[datetime] = None
    reservation_start_time: datetime
    reservation_status: str
    status: Optional[str] = None
    session_id: Optional[str] = None
    created_at: datetime
    updated_at: Optional[datetime] = None

    class Config:
        from_attributes = True


# Alias for backward compatibility
ReservationOut = ReservationResponse


class ReservationUpdate(BaseModel):
    user_name: Optional[str] = None
    driver_name: Optional[str] = None
    vehicle_number: Optional[str] = None
    phone_number: Optional[str] = None
    reservation_status: Optional[ReservationStatusEnum] = None
    status: Optional[ReservationStatusEnum] = None

    @field_validator("vehicle_number")
    @classmethod
    def validate_vehicle_number(cls, v: Optional[str]) -> Optional[str]:
        if v is None:
            return v
        v_upper = v.strip().upper()
        if not VEHICLE_NUMBER_REGEX.match(v_upper):
            raise ValueError(
                "Invalid vehicle number format. Required format: AA NN AA NNNN with optional spaces (e.g., AP 39 AB 1234 or AP39AB1234)."
            )
        return v_upper

    @field_validator("phone_number")
    @classmethod
    def validate_phone_number(cls, v: Optional[str]) -> Optional[str]:
        if v is None:
            return v
        if not isinstance(v, str) or not MOBILE_NUMBER_REGEX.match(v):
            raise ValueError("Mobile number must contain exactly 10 digits.")
        return v


class ReservationStatusUpdate(BaseModel):
    status: ReservationStatusEnum
    reason: Optional[str] = None


class ReservationCancelResponse(BaseModel):
    reservation_id: str
    status: str
    message: str
