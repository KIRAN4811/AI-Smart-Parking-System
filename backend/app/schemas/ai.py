from pydantic import BaseModel, Field
from typing import List, Optional, Dict, Any


class BoundingBox(BaseModel):
    x_min: float
    y_min: float
    x_max: float
    y_max: float


class SlotDetectionResult(BaseModel):
    slot_id: Optional[int] = None
    slot_number: Optional[str] = None
    status: str  # AVAILABLE or OCCUPIED
    confidence: float
    bbox: Optional[BoundingBox] = None


class PredictResponse(BaseModel):
    """
    Standard Response Payload for POST /api/v1/predict
    """
    success: bool = True
    filename: str
    original_image: Optional[str] = None
    available_slots: int
    occupied_slots: int
    total_slots: int
    occupancy_percentage: float
    prediction_image: str
    updated_map: Optional[Dict[str, Any]] = Field(default=None, description="Synchronized fixed parking map payload")
    slot_status_list: Optional[List[Dict[str, Any]]] = Field(default=None, description="List of slot statuses")
    slot_by_slot_status: Optional[List[Dict[str, Any]]] = Field(default=None, description="List of slot statuses for AI route compatibility")
    recommended_slot: Optional[str] = Field(default=None, description="Recommended parking slot ID")
    recommended_slot_number: Optional[str] = Field(default=None, description="Recommended parking slot ID")


class AIDetectionResponse(BaseModel):
    success: bool = True
    filename: Optional[str] = None
    original_image: Optional[str] = None
    prediction_image: Optional[str] = None
    total_slots: int
    available_slots: int
    occupied_slots: int
    occupancy_percentage: float
    slot_by_slot_status: List[SlotDetectionResult]
    slot_status_list: Optional[List[Dict[str, Any]]] = None
    recommended_slot: Optional[str] = None
    recommended_slot_number: Optional[str] = None
    updated_map: Optional[Dict[str, Any]] = None

