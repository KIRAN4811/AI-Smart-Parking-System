"""
Slot validation engine for geometry verification.
"""

import cv2
import numpy as np
from typing import List, Tuple, Optional, Set
from dataclasses import dataclass
from .schema import ParkingSlot
from .config import (
    MIN_SLOT_AREA,
    MAX_SLOT_AREA,
    MIN_CORNER_DISTANCE,
    MIN_ASPECT_RATIO,
    MAX_ASPECT_RATIO,
)


@dataclass
class ValidationResult:
    is_valid: bool
    warnings: List[str]
    errors: List[str]


class SlotValidator:
    """
    Automated validator to verify geometric integrity of parking slots.
    """

    def __init__(
        self,
        min_area: float = MIN_SLOT_AREA,
        max_area: float = MAX_SLOT_AREA,
        min_corner_dist: float = MIN_CORNER_DISTANCE,
        min_aspect_ratio: float = MIN_ASPECT_RATIO,
        max_aspect_ratio: float = MAX_ASPECT_RATIO,
    ):
        self.min_area = min_area
        self.max_area = max_area
        self.min_corner_dist = min_corner_dist
        self.min_aspect_ratio = min_aspect_ratio
        self.max_aspect_ratio = max_aspect_ratio

    def validate(self, points: List[List[int]]) -> ValidationResult:
        """
        Run full battery of geometric validation checks on a set of 4 points.
        """
        errors: List[str] = []
        warnings: List[str] = []

        # Check 1: Point count
        if len(points) != 4:
            errors.append(f"Slot must have exactly 4 corner points (got {len(points)}).")
            return ValidationResult(is_valid=False, warnings=warnings, errors=errors)

        pts = np.array(points, dtype=np.float32)

        # Check 2: Unique / separated points
        for i in range(4):
            for j in range(i + 1, 4):
                dist = np.linalg.norm(pts[i] - pts[j])
                if dist < self.min_corner_dist:
                    errors.append(
                        f"Corners {i+1} and {j+1} are too close ({dist:.1f}px < {self.min_corner_dist}px)."
                    )

        if errors:
            return ValidationResult(is_valid=False, warnings=warnings, errors=errors)

        contour = np.array(points, dtype=np.int32).reshape((-1, 1, 2))

        # Check 3: Convexity
        is_convex = bool(cv2.isContourConvex(contour))
        if not is_convex:
            errors.append("Polygon is non-convex or self-intersecting.")

        # Check 4: Enclosed Area
        area = float(abs(cv2.contourArea(contour)))
        if area < self.min_area:
            errors.append(f"Slot area too small ({area:.1f}px² < {self.min_area}px²).")
        elif area > self.max_area:
            errors.append(f"Slot area too large ({area:.1f}px² > {self.max_area}px²).")

        # Check 5: Aspect Ratio / Side Lengths
        rect = cv2.minAreaRect(pts.reshape((-1, 1, 2)))
        (w, h) = rect[1]
        if w > 0 and h > 0:
            aspect = max(w, h) / min(w, h)
            if aspect > self.max_aspect_ratio:
                warnings.append(
                    f"Slot aspect ratio is unusually long ({aspect:.2f} > {self.max_aspect_ratio})."
                )
            elif aspect < self.min_aspect_ratio:
                warnings.append(
                    f"Slot aspect ratio is unusually square ({aspect:.2f} < {self.min_aspect_ratio})."
                )
        else:
            errors.append("Invalid slot dimensions (zero width or height).")

        is_valid = len(errors) == 0
        return ValidationResult(is_valid=is_valid, warnings=warnings, errors=errors)

    def validate_dataset(self, slots: List[ParkingSlot]) -> ValidationResult:
        """
        Validate an entire dataset of slots for ID uniqueness, polygon overlap, and individual geometry.
        """
        errors: List[str] = []
        warnings: List[str] = []

        seen_ids: Set[int] = set()
        for slot in slots:
            # Check duplicate ID
            if slot.slot_id in seen_ids:
                errors.append(f"Duplicate Slot ID: #{slot.slot_id}")
            seen_ids.add(slot.slot_id)

            # Check individual slot geometry
            res = self.validate(slot.points)
            if not res.is_valid:
                for err in res.errors:
                    errors.append(f"Slot #{slot.slot_id}: {err}")
            for w in res.warnings:
                warnings.append(f"Slot #{slot.slot_id}: {w}")

        # Check polygon overlaps
        for i in range(len(slots)):
            for j in range(i + 1, len(slots)):
                s1, s2 = slots[i], slots[j]
                c1 = np.array(s1.points, dtype=np.float32).reshape((-1, 1, 2))
                c2 = np.array(s2.points, dtype=np.float32).reshape((-1, 1, 2))
                inter_res, _ = cv2.intersectConvexConvex(c1, c2)
                if inter_res > 1.0:
                    errors.append(
                        f"Overlapping polygons: Slot #{s1.slot_id} and Slot #{s2.slot_id} overlap by {inter_res:.1f}px²."
                    )

        is_valid = len(errors) == 0
        return ValidationResult(is_valid=is_valid, warnings=warnings, errors=errors)

