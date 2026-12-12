"""
Main Synthetic Parking Dataset Generator Script
Reads calibrated parking slots from SQLite database, composites vehicle sprites onto the map,
and generates matching YOLO annotations (.txt) and synthetic images (.jpg).
"""

import os
import sys
import random
import logging
from PIL import Image

# Add root directory to sys.path
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..")))

from dataset_generator import config
from dataset_generator.database import fetch_calibrated_slots
from dataset_generator.image_utils import load_car_sprites, composite_car_on_slot
from dataset_generator.label_generator import save_yolo_label_file

logging.basicConfig(level=logging.INFO, format="%(asctime)s | %(levelname)s | %(message)s")
logger = logging.getLogger("dataset_generator")


def generate_dataset(
    num_images: int = config.NUMBER_OF_IMAGES,
    min_occupied: int = config.MIN_OCCUPIED_SLOTS,
    max_occupied: int = config.MAX_OCCUPIED_SLOTS,
    random_seed: int = config.RANDOM_SEED,
    output_images_dir: str = config.OUTPUT_IMAGES_DIR,
    output_labels_dir: str = config.OUTPUT_LABELS_DIR,
    car_images_dir: str = config.CAR_IMAGES_DIR,
    bg_image_path: str = config.BACKGROUND_IMAGE_PATH,
    db_path: str = config.DATABASE_PATH
):
    """
    Orchestrates synthetic dataset generation.
    """
    logger.info("==================================================")
    logger.info("Starting Synthetic Parking Dataset Generator")
    logger.info("==================================================")

    if random_seed is not None:
        random.seed(random_seed)
        logger.info(f"Random seed set to: {random_seed}")

    # 1. Read calibrated slots directly from SQLite database
    slots = fetch_calibrated_slots(db_path)
    total_available_slots = len(slots)
    logger.info(f"Loaded {total_available_slots} calibrated parking slots from SQLite database.")

    if total_available_slots == 0:
        raise RuntimeError("No calibrated parking slots found in database!")

    # 2. Check and load background map image
    if not os.path.exists(bg_image_path):
        raise FileNotFoundError(f"Background parking map image missing at: {bg_image_path}")

    base_bg_img = Image.open(bg_image_path).convert("RGB")
    canvas_w, canvas_h = base_bg_img.size
    logger.info(f"Loaded background image '{os.path.basename(bg_image_path)}' ({canvas_w}x{canvas_h}).")

    # 3. Load car sprites from car_images directory
    car_sprites = load_car_sprites(car_images_dir)
    logger.info(f"Loaded {len(car_sprites)} top-view car PNG sprites.")

    # 4. Prepare output directories
    os.makedirs(output_images_dir, exist_ok=True)
    os.makedirs(output_labels_dir, exist_ok=True)

    # 5. Generate Synthetic Images & YOLO Labels
    min_occ = max(0, min(min_occupied, total_available_slots))
    max_occ = max(min_occ, min(max_occupied, total_available_slots))

    logger.info(f"Generating {num_images} images with {min_occ}-{max_occ} occupied slots per frame...")

    for i in range(1, num_images + 1):
        bg_copy = base_bg_img.copy()

        # Decide random number of occupied slots for this frame
        num_occupied = random.randint(min_occ, max_occ)
        occupied_slots = random.sample(slots, num_occupied)

        frame_bboxes = []

        for slot in occupied_slots:
            car_sprite = random.choice(car_sprites)
            bg_copy, bbox_pixel = composite_car_on_slot(
                bg_img=bg_copy,
                car_sprite=car_sprite,
                slot_info=slot,
                canvas_w=canvas_w,
                canvas_h=canvas_h
            )
            frame_bboxes.append(bbox_pixel)

        # Save synthetic image (.jpg)
        filename_stem = f"frame_{i:04d}"
        img_filename = f"{filename_stem}.jpg"
        img_out_path = os.path.join(output_images_dir, img_filename)
        bg_copy.save(img_out_path, "JPEG", quality=92)

        # Save YOLO annotation (.txt)
        label_filename = f"{filename_stem}.txt"
        label_out_path = os.path.join(output_labels_dir, label_filename)
        save_yolo_label_file(
            output_filepath=label_out_path,
            bboxes=frame_bboxes,
            img_w=canvas_w,
            img_h=canvas_h,
            class_id=config.YOLO_CLASS_ID
        )

        if i % 10 == 0 or i == num_images:
            logger.info(f"Progress: [{i}/{num_images}] Generated '{img_filename}' with {num_occupied} vehicle bounding boxes.")

    logger.info("==================================================")
    logger.info(f"Dataset Generation Complete! Saved {num_images} images to '{output_images_dir}' and {num_images} labels to '{output_labels_dir}'.")
    logger.info("==================================================")


if __name__ == "__main__":
    generate_dataset()
