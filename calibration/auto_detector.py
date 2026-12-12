"""
Semi-automated parking slot line and contour candidate detector.
"""

import cv2
import numpy as np
import logging
from pathlib import Path
from typing import List, Optional

from .schema import ParkingSlot
from .geometry import compute_slot_metadata
from .validator import SlotValidator

logger = logging.getLogger(__name__)


class SlotAutoDetector:
    """
    Automated line / contour detector to analyze parking_map.png
    and detect initial candidate parking slots.
    """

    def __init__(self, validator: Optional[SlotValidator] = None):
        self.validator = validator or SlotValidator()

    def detect_slots(self, image_path: Path) -> List[ParkingSlot]:
        """
        Detect candidate 4-corner parking slot polygons using OpenCV morphological operations
        and contour filtering.
        """
        img = cv2.imread(str(image_path))
        if img is None:
            logger.error(f"Auto-detector failed to open image: {image_path}")
            return []

        gray = cv2.cvtColor(img, cv2.COLOR_BGR2GRAY)
        blur = cv2.GaussianBlur(gray, (5, 5), 0)

        # Adaptive thresholding to extract parking line markings
        thresh = cv2.adaptiveThreshold(
            blur, 255, cv2.ADAPTIVE_THRESH_GAUSSIAN_C, cv2.THRESH_BINARY_INV, 15, 3
        )

        # Morphological close to bridge gaps in parking lines
        kernel = cv2.getStructuringElement(cv2.MORPH_RECT, (3, 3))
        closed = cv2.morphologyEx(thresh, cv2.MORPH_CLOSE, kernel, iterations=2)

        # Find external contours
        contours, _ = cv2.findContours(closed, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)

        candidate_slots: List[ParkingSlot] = []
        slot_counter = 1

        for cnt in contours:
            area = cv2.contourArea(cnt)
            if area < self.validator.min_area or area > self.validator.max_area:
                continue

            # Approximate contour to polygon
            peri = cv2.arcLength(cnt, True)
            approx = cv2.approxPolyDP(cnt, 0.04 * peri, True)

            # Accept quadrilaterals or get minimum area bounding rectangle
            if len(approx) == 4:
                pts = approx.reshape((4, 2)).tolist()
            else:
                rect = cv2.minAreaRect(cnt)
                box = cv2.boxPoints(rect)
                pts = np.int32(box).tolist()

            # Validate geometric candidate
            val_res = self.validator.validate(pts)
            if val_res.is_valid:
                slot = compute_slot_metadata(slot_id=slot_counter, points=pts)
                candidate_slots.append(slot)
                slot_counter += 1

        logger.info(f"Auto-detected {len(candidate_slots)} candidate slots.")
        return candidate_slots
