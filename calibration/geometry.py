"""
Geometry processing engine for parking slot polygon operations.
"""

import cv2
import numpy as np
from typing import List, Tuple, Dict, Any
from .schema import ParkingSlot


def order_points_clockwise(points: List[List[int]]) -> List[List[int]]:
    """
    Sort 4 points in consistent clockwise order:
    [0]: Top-Left (TL)
    [1]: Top-Right (TR)
    [2]: Bottom-Right (BR)
    [3]: Bottom-Left (BL)
    """
    if len(points) != 4:
        return points

    pts = np.array(points, dtype="float32")

    # Sum of coordinates: x + y (TL has smallest sum, BR has largest sum)
    s = pts.sum(axis=1)
    tl = pts[np.argmin(s)]
    br = pts[np.argmax(s)]

    # Difference of coordinates: y - x (TR has smallest diff, BL has largest diff)
    diff = np.diff(pts, axis=1)
    tr = pts[np.argmin(diff)]
    bl = pts[np.argmax(diff)]

    rect = np.array([tl, tr, br, bl], dtype="float32")
    return [[int(round(p[0])), int(round(p[1]))] for p in rect]


def calculate_center(points: List[List[int]]) -> List[float]:
    """Calculate geometric centroid [cx, cy] of corner points."""
    pts = np.array(points, dtype=np.float32)
    cx = float(np.mean(pts[:, 0]))
    cy = float(np.mean(pts[:, 1]))
    return [round(cx, 2), round(cy, 2)]


def calculate_min_area_rect(points: List[List[int]]) -> Tuple[float, float, float]:
    """
    Compute minimum area bounding rectangle properties using OpenCV.
    Returns: (width, height, angle_in_degrees)
    """
    pts = np.array(points, dtype=np.float32).reshape((-1, 1, 2))
    rect = cv2.minAreaRect(pts)
    (center_x, center_y), (width, height), angle = rect

    # Standardize orientation so width is longer or consistent
    if width < height:
        width, height = height, width
        angle = angle + 90.0

    # Normalize angle between -90 and 90 degrees
    while angle > 90.0:
        angle -= 180.0
    while angle <= -90.0:
        angle += 180.0

    return float(width), float(height), float(angle)


def calculate_polygon_area(points: List[List[int]]) -> float:
    """Calculate exact enclosed area of 4-point polygon in pixels."""
    pts = np.array(points, dtype=np.int32).reshape((-1, 1, 2))
    return float(abs(cv2.contourArea(pts)))


def calculate_bounding_box(points: List[List[int]]) -> List[int]:
    """Compute axis-aligned bounding box [x, y, width, height]."""
    pts = np.array(points, dtype=np.int32)
    x_min = int(np.min(pts[:, 0]))
    y_min = int(np.min(pts[:, 1]))
    x_max = int(np.max(pts[:, 0]))
    y_max = int(np.max(pts[:, 1]))
    width = int(x_max - x_min)
    height = int(y_max - y_min)
    return [x_min, y_min, width, height]


def classify_orientation(angle: float, width: float, height: float, points: List[List[int]]) -> str:
    """
    Classify slot orientation:
    - VERTICAL: slot is predominantly oriented along Y-axis (tilt near 0° or 180° / ±15°)
    - HORIZONTAL: slot is predominantly oriented along X-axis (tilt near 90° or -90° / ±15°)
    - ANGLED: slot is angled (slant / diagonal parking)
    """
    abs_angle = abs(angle)
    
    # Check bounding box height vs width ratio
    bbox = calculate_bounding_box(points)
    bw, bh = bbox[2], bbox[3]

    if abs_angle < 20.0 or abs_angle > 160.0:
        return "VERTICAL" if bh >= bw else "HORIZONTAL"
    elif 70.0 <= abs_angle <= 110.0:
        return "HORIZONTAL" if bw >= bh else "VERTICAL"
    else:
        return "ANGLED"


def compute_slot_metadata(slot_id: int, points: List[List[int]]) -> ParkingSlot:
    """
    Factory function to compute full ParkingSlot metadata object from 4 raw corner points.
    """
    ordered_pts = order_points_clockwise(points)
    center = calculate_center(ordered_pts)
    width, height, angle = calculate_min_area_rect(ordered_pts)
    area = calculate_polygon_area(ordered_pts)
    bbox = calculate_bounding_box(ordered_pts)
    orientation = classify_orientation(angle, width, height, ordered_pts)

    return ParkingSlot(
        slot_id=slot_id,
        points=ordered_pts,
        center=center,
        width=width,
        height=height,
        angle=angle,
        area=area,
        bounding_box=bbox,
        orientation=orientation,
        is_valid=True,
    )
