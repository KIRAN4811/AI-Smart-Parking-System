"""
Precision bounding box geometry converter and YOLO annotation formatter.
"""

import math
from typing import Tuple, List, Optional
from dataclasses import dataclass


@dataclass
class YOLOAnnotation:
    """
    Representation of a single normalized YOLO annotation line.
    """
    class_id: int
    x_center: float
    y_center: float
    width: float
    height: float

    def to_yolo_string(self, precision: int = 6) -> str:
        """Format to official YOLO text string line."""
        return (
            f"{self.class_id} "
            f"{self.x_center:.{precision}f} "
            f"{self.y_center:.{precision}f} "
            f"{self.width:.{precision}f} "
            f"{self.height:.{precision}f}"
        )

    def to_pixel_bbox(self, img_w: int, img_h: int) -> Tuple[float, float, float, float]:
        """Convert normalized YOLO annotation back to pixel coordinates [xmin, ymin, xmax, ymax]."""
        box_w = self.width * float(img_w)
        box_h = self.height * float(img_h)
        cx = self.x_center * float(img_w)
        cy = self.y_center * float(img_h)

        xmin = cx - box_w / 2.0
        ymin = cy - box_h / 2.0
        xmax = cx + box_w / 2.0
        ymax = cy + box_h / 2.0

        return (xmin, ymin, xmax, ymax)


class BoundingBoxCalculator:
    """
    Calculates pixel-to-YOLO normalized bounding box geometry.
    """

    @staticmethod
    def pixel_to_yolo(
        bbox: Tuple[float, float, float, float],
        img_width: int,
        img_height: int,
        class_id: int = 0,
    ) -> YOLOAnnotation:
        """
        Convert pixel bounding box [xmin, ymin, xmax, ymax] into a YOLOAnnotation object.
        Clamps pixel coordinates to image boundary prior to normalization.
        """
        xmin, ymin, xmax, ymax = bbox

        # Clamp pixel coordinates to image boundaries
        xmin = max(0.0, min(float(img_width), float(xmin)))
        ymin = max(0.0, min(float(img_height), float(ymin)))
        xmax = max(0.0, min(float(img_width), float(xmax)))
        ymax = max(0.0, min(float(img_height), float(ymax)))

        box_w = xmax - xmin
        box_h = ymax - ymin
        cx = xmin + box_w / 2.0
        cy = ymin + box_h / 2.0

        norm_cx = round(cx / float(img_width), 6)
        norm_cy = round(cy / float(img_height), 6)
        norm_w = round(box_w / float(img_width), 6)
        norm_h = round(box_h / float(img_height), 6)

        return YOLOAnnotation(
            class_id=class_id,
            x_center=norm_cx,
            y_center=norm_cy,
            width=norm_w,
            height=norm_h,
        )

    @staticmethod
    def parse_yolo_string(line: str) -> Optional[YOLOAnnotation]:
        """Parse a line of text into a YOLOAnnotation object."""
        parts = line.strip().split()
        if len(parts) != 5:
            return None
        try:
            class_id = int(parts[0])
            xc = float(parts[1])
            yc = float(parts[2])
            w = float(parts[3])
            h = float(parts[4])
            return YOLOAnnotation(class_id, xc, yc, w, h)
        except Exception:
            return None
