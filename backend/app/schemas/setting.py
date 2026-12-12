from pydantic import BaseModel, Field
from typing import Optional, Dict


class SystemSettingOut(BaseModel):
    yolo_model_path: str = "Models/best_v1.pt"
    confidence_threshold: float = Field(default=0.25, ge=0.05, le=1.0)
    inference_interval: int = Field(default=5, ge=1, le=3600)  # seconds
    max_reservation_duration: int = Field(default=120, ge=5, le=1440)  # minutes
    parking_capacity: int = Field(default=42, ge=42, le=42)  # Read-only calibrated 42 capacity
    reservation_timeout: int = Field(default=15, ge=1, le=120)  # minutes
    recommendation_strategy: str = Field(default="nearest", pattern="^(nearest|available_first|zone_a)$")
    reservation_enabled: bool = True
    system_theme: str = "dark"
    updated_at: Optional[str] = None


class SystemSettingUpdate(BaseModel):
    yolo_model_path: Optional[str] = None
    confidence_threshold: Optional[float] = Field(default=None, ge=0.05, le=1.0)
    inference_interval: Optional[int] = Field(default=None, ge=1, le=3600)
    max_reservation_duration: Optional[int] = Field(default=None, ge=5, le=1440)
    parking_capacity: Optional[int] = Field(default=None, ge=42, le=42)
    reservation_timeout: Optional[int] = Field(default=None, ge=1, le=120)
    recommendation_strategy: Optional[str] = Field(default=None, pattern="^(nearest|available_first|zone_a)$")
    reservation_enabled: Optional[bool] = None
    system_theme: Optional[str] = None
