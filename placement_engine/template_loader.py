"""
Vehicle template loader and color augmentation engine.
"""

import os
import random
import logging
import numpy as np
from pathlib import Path
from typing import List, Optional
from dataclasses import dataclass
from PIL import Image, ImageDraw

logger = logging.getLogger(__name__)


@dataclass
class LoadedVehicleTemplate:
    name: str
    image: Image.Image
    width: int
    height: int
    aspect_ratio: float


class VehicleTemplateLoader:
    """
    Scans vehicle_folder for transparent RGBA PNG templates, validates them,
    pre-loads them into memory, and applies dynamic HSV color variation.
    """

    def __init__(self, vehicle_folder: Path):
        self.vehicle_folder = Path(vehicle_folder)
        self.templates: List[LoadedVehicleTemplate] = []
        self.load_templates()

    def load_templates(self) -> None:
        """Scan directory and load all PNG vehicle templates."""
        self.vehicle_folder.mkdir(parents=True, exist_ok=True)
        png_files = sorted([p for p in self.vehicle_folder.glob("*.png") if p.is_file()])

        if not png_files:
            logger.warning(
                f"No PNG vehicle templates found in '{self.vehicle_folder}'. Auto-generating fallback vehicle sprites."
            )
            self._generate_fallback_sprites()
            png_files = sorted([p for p in self.vehicle_folder.glob("*.png") if p.is_file()])

        self.templates = []
        for pth in png_files:
            try:
                img = Image.open(pth).convert("RGBA")
                w, h = img.size
                aspect = float(h) / float(w) if w > 0 else 1.0
                tmpl = LoadedVehicleTemplate(
                    name=pth.name,
                    image=img,
                    width=w,
                    height=h,
                    aspect_ratio=aspect,
                )
                self.templates.append(tmpl)
            except Exception as e:
                logger.error(f"Failed to load vehicle PNG template '{pth}': {e}")

        if not self.templates:
            raise RuntimeError(f"No valid vehicle PNG templates could be loaded from '{self.vehicle_folder}'.")

        logger.info(f"Loaded {len(self.templates)} transparent vehicle templates into memory.")

    def get_random_template(self) -> LoadedVehicleTemplate:
        """Return a random vehicle template."""
        return random.choice(self.templates)

    @staticmethod
    def augment_color(template_image: Image.Image) -> Image.Image:
        """
        Apply realistic color variation (HSV hue shift and saturation adjustment)
        to a transparent RGBA vehicle PNG while preserving alpha transparency and dark accents.
        """
        img_arr = np.array(template_image)
        if img_arr.shape[2] < 4:
            return template_image

        alpha = img_arr[:, :, 3]
        rgb = img_arr[:, :, :3]

        # Convert RGB to HSV
        import cv2
        hsv = cv2.cvtColor(rgb, cv2.COLOR_RGB2HSV).astype(np.float32)

        # Random hue shift (-180 to +180)
        hue_shift = random.uniform(-60.0, 60.0)
        hsv[:, :, 0] = (hsv[:, :, 0] + hue_shift) % 180.0

        # Random saturation scaling (80% to 120%)
        sat_scale = random.uniform(0.8, 1.2)
        hsv[:, :, 1] = np.clip(hsv[:, :, 1] * sat_scale, 0, 255)

        # Convert back to RGB
        aug_rgb = cv2.cvtColor(hsv.astype(np.uint8), cv2.COLOR_HSV2RGB)

        # Re-assemble RGBA
        aug_rgba = np.dstack((aug_rgb, alpha))
        return Image.fromarray(aug_rgba, "RGBA")

    def _generate_fallback_sprites(self) -> None:
        """Generate high quality sample top-view vehicle PNGs if directory is empty."""
        configs = [
            {"name": "sedan_red.png", "body": (220, 38, 38, 255), "roof": (153, 27, 27, 255)},
            {"name": "sedan_blue.png", "body": (37, 99, 235, 255), "roof": (30, 58, 138, 255)},
            {"name": "suv_black.png", "body": (30, 41, 59, 255), "roof": (15, 23, 42, 255)},
            {"name": "hatchback_white.png", "body": (241, 245, 249, 255), "roof": (203, 213, 225, 255)},
            {"name": "sports_yellow.png", "body": (234, 179, 8, 255), "roof": (161, 98, 7, 255)},
            {"name": "compact_silver.png", "body": (148, 163, 184, 255), "roof": (100, 116, 139, 255)},
        ]

        w, h = 120, 260
        for cfg in configs:
            out_path = self.vehicle_folder / cfg["name"]
            img = Image.new("RGBA", (w, h), (0, 0, 0, 0))
            draw = ImageDraw.Draw(img)

            # Tires
            draw.rectangle([6, 35, 20, 75], fill=(20, 20, 20, 255))
            draw.rectangle([w - 20, 35, w - 6, 75], fill=(20, 20, 20, 255))
            draw.rectangle([6, h - 75, 20, h - 35], fill=(20, 20, 20, 255))
            draw.rectangle([w - 20, h - 75, w - 6, h - 35], fill=(20, 20, 20, 255))

            # Body
            draw.rounded_rectangle([12, 15, w - 12, h - 15], radius=22, fill=cfg["body"], outline=(10, 10, 10, 250), width=2)

            # Windshield & Roof
            draw.rounded_rectangle([22, 68, w - 22, 105], radius=8, fill=(30, 41, 59, 230))
            draw.rounded_rectangle([20, 102, w - 20, 185], radius=12, fill=cfg["roof"])
            draw.rounded_rectangle([24, 182, w - 24, 212], radius=6, fill=(30, 41, 59, 230))

            img.save(out_path, "PNG")
