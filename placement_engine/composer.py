"""
Alpha-blending compositing engine for vehicle placement onto parking map.
"""

import logging
from pathlib import Path
from typing import List, Tuple
from PIL import Image

from .slot_transformer import TransformedVehicle

logger = logging.getLogger(__name__)


class PlacementComposer:
    """
    Composites transformed RGBA vehicle sprites onto reference parking_map.png.
    """

    def __init__(self, parking_map_path: Path):
        self.map_path = Path(parking_map_path)
        if not self.map_path.exists():
            raise FileNotFoundError(f"Reference parking map image missing at '{self.map_path}'")

        # Load reference map image into memory once
        self.base_map_img = Image.open(self.map_path).convert("RGBA")
        self.width, self.height = self.base_map_img.size
        logger.info(f"Loaded reference map '{self.map_path.name}' ({self.width}x{self.height} px).")

    def composite_frame(
        self, vehicles: List[TransformedVehicle]
    ) -> Tuple[Image.Image, List[Tuple[float, float, float, float]]]:
        """
        Composite a list of transformed vehicles onto a copy of the base parking map.
        Returns:
            - Composite PIL Image (RGBA/RGB)
            - List of YOLO normalized bounding boxes [(cx, cy, w, h), ...]
        """
        canvas = self.base_map_img.copy()
        yolo_bboxes: List[Tuple[float, float, float, float]] = []

        for veh in vehicles:
            # Paste vehicle image onto canvas using its alpha channel as mask
            canvas.alpha_composite(veh.image, dest=(veh.top_left_x, veh.top_left_y))
            yolo_bboxes.append(veh.yolo_bbox)

        return canvas, yolo_bboxes
