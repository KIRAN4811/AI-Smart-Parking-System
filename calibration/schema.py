"""
Data schemas and Pydantic models for parking slot metadata.
"""

from typing import List, Tuple, Dict, Any, Optional
from pydantic import BaseModel, Field
from datetime import datetime, timezone


class Point(BaseModel):
    """2D Integer Point Coordinate [x, y]."""
    x: int
    y: int

    def to_list(self) -> List[int]:
        return [self.x, self.y]

    @classmethod
    def from_list(cls, coords: List[int]) -> "Point":
        return cls(x=int(coords[0]), y=int(coords[1]))


class BoundingBox(BaseModel):
    """Axis-aligned bounding box [x, y, width, height]."""
    x: int
    y: int
    width: int
    height: int

    def to_list(self) -> List[int]:
        return [self.x, self.y, self.width, self.height]


class ParkingSlot(BaseModel):
    """
    Metadata representation for an individual calibrated parking slot.
    Contains exact 4 corner coordinates, centroid, oriented rect dimensions,
    area, angle, orientation, and validation status.
    """
    slot_id: int = Field(..., description="Unique numerical ID of the parking slot")
    points: List[List[int]] = Field(
        ..., description="List of 4 corner coordinates [[x1, y1], [x2, y2], [x3, y3], [x4, y4]] in clockwise order"
    )
    center: List[float] = Field(..., description="Geometric center/centroid coordinates [cx, cy]")
    width: float = Field(..., description="Width of minimum area bounding rectangle in pixels")
    height: float = Field(..., description="Height of minimum area bounding rectangle in pixels")
    angle: float = Field(..., description="Rotation angle of slot in degrees (-90 to +90)")
    area: float = Field(..., description="Enclosed polygon area in square pixels")
    bounding_box: List[int] = Field(..., description="Axis-aligned bounding box [x, y, w, h]")
    orientation: str = Field(..., description="Categorical orientation: VERTICAL, HORIZONTAL, or ANGLED")
    is_valid: bool = Field(default=True, description="Whether the slot passed geometric validation checks")
    created_at: Optional[str] = Field(default_factory=lambda: datetime.now(timezone.utc).isoformat())

    def dict_export(self) -> Dict[str, Any]:
        """Convert model to clean JSON-serializable dictionary following project spec."""
        return {
            "slot_id": self.slot_id,
            "points": self.points,
            "center": [round(float(c), 2) for c in self.center],
            "width": round(float(self.width), 2),
            "height": round(float(self.height), 2),
            "angle": round(float(self.angle), 2),
            "area": round(float(self.area), 2),
            "bounding_box": [int(v) for v in self.bounding_box],
            "orientation": self.orientation,
            "is_valid": self.is_valid,
        }


class MapMetadata(BaseModel):
    """Metadata regarding the parent reference image map."""
    image_name: str = "parking_map.png"
    image_width: int = 1254
    image_height: int = 1254
    total_slots: int = 0
    calibrated_at: str = Field(default_factory=lambda: datetime.now(timezone.utc).isoformat())


class SlotCoordinatesData(BaseModel):
    """Root container for all slot coordinates and map metadata."""
    metadata: MapMetadata = Field(default_factory=MapMetadata)
    slots: List[ParkingSlot] = Field(default_factory=list)

    def get_slot_by_id(self, slot_id: int) -> Optional[ParkingSlot]:
        for slot in self.slots:
            if slot.slot_id == slot_id:
                return slot
        return None
