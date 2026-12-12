"""
Image Utilities for Synthetic Parking Dataset Generator
Handles top-view car sprite loading, auto-generation of car PNGs if missing,
rotation, scaling, positioning jitter, and alpha-blending compositing onto background map.
"""

import os
import random
from typing import List, Tuple, Dict, Any, Optional
from PIL import Image, ImageDraw, ImageFilter


def generate_sample_top_view_car_sprites(output_dir: str):
    """
    Auto-generates clean, realistic top-view vehicle PNG sprites with transparent backgrounds.
    Creates 6 distinct vehicle types/colors (Sedan, SUV, Hatchback, Sports, Compact, Van).
    """
    os.makedirs(output_dir, exist_ok=True)

    car_configs = [
        {"name": "sedan_red.png", "body": (220, 38, 38, 255), "roof": (153, 27, 27, 255), "glass": (30, 41, 59, 230), "accent": (254, 202, 202, 255)},
        {"name": "sedan_blue.png", "body": (37, 99, 235, 255), "roof": (30, 58, 138, 255), "glass": (15, 23, 42, 230), "accent": (191, 219, 254, 255)},
        {"name": "suv_black.png", "body": (30, 41, 59, 255), "roof": (15, 23, 42, 255), "glass": (71, 85, 105, 230), "accent": (148, 163, 184, 255)},
        {"name": "hatchback_white.png", "body": (241, 245, 249, 255), "roof": (203, 213, 225, 255), "glass": (30, 41, 59, 230), "accent": (255, 255, 255, 255)},
        {"name": "sports_yellow.png", "body": (234, 179, 8, 255), "roof": (161, 98, 7, 255), "glass": (15, 23, 42, 230), "accent": (254, 240, 138, 255)},
        {"name": "compact_silver.png", "body": (148, 163, 184, 255), "roof": (100, 116, 139, 255), "glass": (30, 41, 59, 230), "accent": (226, 232, 240, 255)},
        {"name": "suv_darkgreen.png", "body": (22, 101, 52, 255), "roof": (20, 83, 45, 255), "glass": (15, 23, 42, 230), "accent": (187, 247, 208, 255)},
        {"name": "sedan_charcoal.png", "body": (71, 85, 105, 255), "roof": (51, 65, 85, 255), "glass": (15, 23, 42, 230), "accent": (203, 213, 225, 255)},
    ]

    base_w, base_h = 120, 260  # Vertical top-view base canvas (width x height)

    for cfg in car_configs:
        file_path = os.path.join(output_dir, cfg["name"])
        if os.path.exists(file_path):
            continue

        img = Image.new("RGBA", (base_w, base_h), (0, 0, 0, 0))
        draw = ImageDraw.Draw(img)

        # Wheels / Tires (4 corners)
        tire_w, tire_h = 14, 40
        draw.rectangle([6, 35, 6 + tire_w, 35 + tire_h], fill=(20, 20, 20, 255))
        draw.rectangle([base_w - 6 - tire_w, 35, base_w - 6, 35 + tire_h], fill=(20, 20, 20, 255))
        draw.rectangle([6, base_h - 75, 6 + tire_w, base_h - 75 + tire_h], fill=(20, 20, 20, 255))
        draw.rectangle([base_w - 6 - tire_w, base_h - 75, base_w - 6, base_h - 75 + tire_h], fill=(20, 20, 20, 255))

        # Main Car Body (Rounded Box)
        body_box = [12, 15, base_w - 12, base_h - 15]
        draw.rounded_rectangle(body_box, radius=22, fill=cfg["body"], outline=(10, 10, 10, 200), width=2)

        # Hood Lines
        draw.line([25, 55, base_w - 25, 55], fill=cfg["accent"], width=2)

        # Front Windshield
        windshield = [22, 68, base_w - 22, 105]
        draw.rounded_rectangle(windshield, radius=8, fill=cfg["glass"])

        # Car Roof
        roof_box = [20, 102, base_w - 20, 185]
        draw.rounded_rectangle(roof_box, radius=12, fill=cfg["roof"])

        # Rear Windshield
        rear_glass = [24, 182, base_w - 24, 212]
        draw.rounded_rectangle(rear_glass, radius=6, fill=cfg["glass"])

        # Side Mirrors
        draw.ellipse([2, 75, 13, 92], fill=cfg["body"], outline=(10, 10, 10, 250))
        draw.ellipse([base_w - 13, 75, base_w - 2, 92], fill=cfg["body"], outline=(10, 10, 10, 250))

        # Headlights (Yellow/White glow at top)
        draw.polygon([(18, 16), (36, 16), (30, 24), (18, 24)], fill=(254, 240, 138, 255))
        draw.polygon([(base_w - 36, 16), (base_w - 18, 16), (base_w - 18, 24), (base_w - 30, 24)], fill=(254, 240, 138, 255))

        # Taillights (Red glow at bottom)
        draw.rectangle([18, base_h - 18, 38, base_h - 14], fill=(239, 68, 68, 255))
        draw.rectangle([base_w - 38, base_h - 18, base_w - 18, base_h - 14], fill=(239, 68, 68, 255))

        img.save(file_path, "PNG")


def load_car_sprites(car_images_dir: str) -> List[Image.Image]:
    """
    Loads all transparent top-view car PNG images from car_images_dir.
    Auto-generates sample sprites if directory contains no PNG images.
    """
    ensure_dir = os.makedirs(car_images_dir, exist_ok=True)
    
    png_files = [f for f in os.listdir(car_images_dir) if f.lower().endswith(".png")]
    if not png_files:
        generate_sample_top_view_car_sprites(car_images_dir)
        png_files = [f for f in os.listdir(car_images_dir) if f.lower().endswith(".png")]

    sprites = []
    for fname in sorted(png_files):
        fpath = os.path.join(car_images_dir, fname)
        try:
            img = Image.open(fpath).convert("RGBA")
            sprites.append(img)
        except Exception as e:
            print(f"Warning: Failed to load car sprite '{fname}': {e}")

    if not sprites:
        raise RuntimeError(f"No valid car PNG sprites found in '{car_images_dir}'.")

    return sprites


def composite_car_on_slot(
    bg_img: Image.Image,
    car_sprite: Image.Image,
    slot_info: Dict[str, Any],
    canvas_w: int,
    canvas_h: int
) -> Tuple[Image.Image, Tuple[float, float, float, float]]:
    """
    Composites a transparent top-view car sprite onto a specific parking slot.
    - Fits car inside slot dimensions based on slot orientation (horizontal vs vertical).
    - Applies slight random scaling (85% - 95% of slot size).
    - Applies subtle position jitter while ensuring car remains fully within slot boundaries.
    - Preserves PNG transparency.
    - Returns updated background image and final pixel bounding box (xmin, ymin, xmax, ymax).
    """
    slot_x_pct = slot_info["x_coordinate"]
    slot_y_pct = slot_info["y_coordinate"]
    slot_w_pct = slot_info["width"]
    slot_h_pct = slot_info["height"]

    # Convert percentages to canvas pixel coordinates
    slot_px_x = (slot_x_pct / 100.0) * canvas_w
    slot_px_y = (slot_y_pct / 100.0) * canvas_h
    slot_px_w = (slot_w_pct / 100.0) * canvas_w
    slot_px_h = (slot_h_pct / 100.0) * canvas_h

    # Determine Slot Orientation
    is_horizontal_slot = slot_px_w > slot_px_h

    # Copy and orient car sprite
    sprite = car_sprite.copy()

    # Base top-view sprites are vertical (height > width).
    # Rotate by 90 or 270 degrees for horizontal slots.
    if is_horizontal_slot:
        rotation_angle = random.choice([90, 270])
        sprite = sprite.rotate(rotation_angle, expand=True)
    else:
        # Subtle rotation variation (-3 to +3 degrees) for natural parking
        rotation_angle = random.choice([0, 180]) + random.uniform(-2.0, 2.0)
        sprite = sprite.rotate(rotation_angle, expand=True, resample=Image.BICUBIC)

    # Random scale factor inside slot (82% to 90% of slot size)
    scale_factor = random.uniform(0.82, 0.90)
    target_w = max(4, int(slot_px_w * scale_factor))
    target_h = max(4, int(slot_px_h * scale_factor))

    # Resize car sprite to fit slot dimensions
    sprite_resized = sprite.resize((target_w, target_h), Image.LANCZOS)

    # Calculate centered position inside slot
    margin_x = max(0, slot_px_w - target_w)
    margin_y = max(0, slot_px_h - target_h)

    # Controlled position jitter within inner 60% of remaining margin
    offset_x = random.uniform(margin_x * 0.2, margin_x * 0.8) if margin_x > 0 else 0
    offset_y = random.uniform(margin_y * 0.2, margin_y * 0.8) if margin_y > 0 else 0

    car_px_x = int(slot_px_x + offset_x)
    car_px_y = int(slot_px_y + offset_y)

    # Composite onto canvas using alpha mask
    bg_img.paste(sprite_resized, (car_px_x, car_px_y), mask=sprite_resized)

    # Exact pixel bounding box
    bbox_pixel = (
        float(car_px_x),
        float(car_px_y),
        float(car_px_x + target_w),
        float(car_px_y + target_h)
    )

    return bg_img, bbox_pixel
