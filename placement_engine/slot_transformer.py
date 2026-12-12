"""
Geometric slot transformation, scaling, rotation, and bounding box engine.
"""

import math
import random
import numpy as np
from typing import Tuple, List, Dict, Any
from dataclasses import dataclass
from PIL import Image

from calibration.schema import ParkingSlot
from .template_loader import LoadedVehicleTemplate


@dataclass
class TransformedVehicle:
    slot_id: int
    image: Image.Image
    top_left_x: int
    top_left_y: int
    bounding_box: Tuple[float, float, float, float]  # [xmin, ymin, xmax, ymax]
    yolo_bbox: Tuple[float, float, float, float]      # [x_center_norm, y_center_norm, w_norm, h_norm]


class SlotVehicleTransformer:
    """
    Transforms a vehicle PNG template to fit precisely inside a calibrated parking slot.
    Calculates scale, rotation angle, centroid positioning, and output bounding boxes.
    """

    @staticmethod
    def transform_vehicle(
        slot: ParkingSlot,
        template: LoadedVehicleTemplate,
        vehicle_image: Image.Image,
        canvas_width: int,
        canvas_height: int,
        scale_ratio: float = 0.85,
    ) -> TransformedVehicle:
        """
        Fit, rotate, and center vehicle_image inside slot boundaries.
        """
        # Determine slot dimensions
        slot_w = float(slot.width)
        slot_h = float(slot.height)
        cx, cy = float(slot.center[0]), float(slot.center[1])

        # Slot orientation angle
        angle = float(slot.angle)

        # Base vehicle sprite orientation is vertical (height > width)
        # Determine if slot is horizontal or vertical
        if slot.orientation == "HORIZONTAL":
            # For horizontal slots, vehicle length aligns along width
            target_length = max(slot_w, slot_h) * scale_ratio
            target_width = min(slot_w, slot_h) * scale_ratio
        elif slot.orientation == "VERTICAL":
            # For vertical slots, vehicle length aligns along height
            target_length = max(slot_w, slot_h) * scale_ratio
            target_width = min(slot_w, slot_h) * scale_ratio
        else:  # ANGLED
            target_length = max(slot_w, slot_h) * scale_ratio
            target_width = min(slot_w, slot_h) * scale_ratio

        # Preserve vehicle template aspect ratio if possible
        if template.aspect_ratio > 0:
            calc_width = target_length / template.aspect_ratio
            target_width = min(target_width, calc_width)

        target_w_px = max(6, int(round(target_width)))
        target_h_px = max(6, int(round(target_length)))

        # 1. Resize base sprite
        resized_sprite = vehicle_image.resize((target_w_px, target_h_px), Image.Resampling.LANCZOS)

        # 2. Apply rotation matching slot angle + minor natural parking jitter
        jitter_angle = random.uniform(-1.5, 1.5)
        total_angle = angle + jitter_angle

        # If slot is vertical, adjust rotation offset so front points up/down
        if slot.orientation == "VERTICAL" and abs(angle - 90.0) < 15.0:
            total_angle = jitter_angle + random.choice([0.0, 180.0])

        rotated_sprite = resized_sprite.rotate(
            total_angle, expand=True, resample=Image.Resampling.BICUBIC
        )

        rot_w, rot_h = rotated_sprite.size

        # 3. Position Centering inside slot with subtle positioning jitter
        jitter_x = random.uniform(-2.0, 2.0)
        jitter_y = random.uniform(-2.0, 2.0)

        paste_x = int(round(cx - rot_w / 2.0 + jitter_x))
        paste_y = int(round(cy - rot_h / 2.0 + jitter_y))

        # Clamp boundaries to canvas
        paste_x = max(0, min(canvas_width - rot_w, paste_x))
        paste_y = max(0, min(canvas_height - rot_h, paste_y))

        # Pixel Bounding Box [xmin, ymin, xmax, ymax]
        xmin = float(paste_x)
        ymin = float(paste_y)
        xmax = float(paste_x + rot_w)
        ymax = float(paste_y + rot_h)
        bbox_pixel = (xmin, ymin, xmax, ymax)

        # Normalized YOLO Bounding Box [x_center_norm, y_center_norm, w_norm, h_norm]
        box_w = xmax - xmin
        box_h = ymax - ymin
        box_cx = xmin + box_w / 2.0
        box_cy = ymin + box_h / 2.0

        yolo_bbox = (
            round(box_cx / float(canvas_width), 6),
            round(box_cy / float(canvas_height), 6),
            round(box_w / float(canvas_width), 6),
            round(box_h / float(canvas_height), 6),
        )

        return TransformedVehicle(
            slot_id=slot.slot_id,
            image=rotated_sprite,
            top_left_x=paste_x,
            top_left_y=paste_y,
            bounding_box=bbox_pixel,
            yolo_bbox=yolo_bbox,
        )
