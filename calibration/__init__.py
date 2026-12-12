"""
Parking Slot Calibration System
================================

A robust, production-quality computer vision system for calibrating,
validating, and exporting parking slot geometric metadata.
"""

from .schema import ParkingSlot, SlotCoordinatesData, Point, BoundingBox
from .geometry import (
    order_points_clockwise,
    calculate_center,
    calculate_min_area_rect,
    calculate_polygon_area,
    classify_orientation,
    compute_slot_metadata,
)
from .validator import SlotValidator, ValidationResult
from .storage import CalibrationStorage
from .visualizer import SlotVisualizer
from .annotator import ParkingSlotAnnotator

__version__ = "1.0.0"

__all__ = [
    "ParkingSlot",
    "SlotCoordinatesData",
    "Point",
    "BoundingBox",
    "order_points_clockwise",
    "calculate_center",
    "calculate_min_area_rect",
    "calculate_polygon_area",
    "classify_orientation",
    "compute_slot_metadata",
    "SlotValidator",
    "ValidationResult",
    "CalibrationStorage",
    "SlotVisualizer",
    "ParkingSlotAnnotator",
]
