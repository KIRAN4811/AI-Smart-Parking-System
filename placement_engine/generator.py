"""
Batch placement engine orchestrator.
"""

import os
import random
import logging
from pathlib import Path
from typing import List, Optional

from calibration.schema import SlotCoordinatesData
from .config import PlacementConfig, OccupancyMode
from .template_loader import VehicleTemplateLoader
from .slot_transformer import SlotVehicleTransformer, TransformedVehicle
from .occupancy_manager import OccupancyManager
from .composer import PlacementComposer

logger = logging.getLogger(__name__)


class PlacementEngine:
    """
    Main orchestrator for generating realistic synthetic parking occupancy images.
    """

    def __init__(self, config: Optional[PlacementConfig] = None):
        self.config = config or PlacementConfig()

        if self.config.random_seed is not None:
            random.seed(self.config.random_seed)
            logger.info(f"Random seed set to: {self.config.random_seed}")

        # 1. Load calibrated parking slots from SQLite database
        self.slot_data: SlotCoordinatesData = self._load_slots_from_db()
        if not self.slot_data.slots:
            raise RuntimeError(
                "No calibrated parking slots found in SQLite database ('parking_slots' table)."
            )

        logger.info(f"Loaded {len(self.slot_data.slots)} calibrated parking slots from SQLite database.")

        # 2. Load vehicle templates
        self.template_loader = VehicleTemplateLoader(
            vehicle_folder=self.config.vehicle_folder
        )

        # 3. Initialize Compositor & Occupancy Manager
        self.composer = PlacementComposer(parking_map_path=self.config.parking_map_path)
        self.occupancy_manager = OccupancyManager()

    def _load_slots_from_db(self) -> SlotCoordinatesData:
        """
        Load calibrated parking slot geometry directly from SQLite database table 'parking_slots'.
        Returns SlotCoordinatesData container holding calibrated ParkingSlot items.
        """
        from backend.app.database import SessionLocal
        from backend.app.crud.parking_slot import get_all_parking_slots
        from calibration.geometry import compute_slot_metadata
        from calibration.schema import SlotCoordinatesData, MapMetadata

        db = SessionLocal()
        try:
            db_slots = get_all_parking_slots(db)
            slots = []
            for db_slot in db_slots:
                slot_id = (
                    int(db_slot.slot_number)
                    if (isinstance(db_slot.slot_number, str) and db_slot.slot_number.isdigit())
                    else db_slot.id
                )
                x = float(db_slot.x_coordinate)
                y = float(db_slot.y_coordinate)
                w = float(db_slot.width)
                h = float(db_slot.height)

                # Construct bounding box 4 corner points
                points = [
                    [int(x), int(y)],
                    [int(x + w), int(y)],
                    [int(x + w), int(y + h)],
                    [int(x), int(y + h)],
                ]
                slot = compute_slot_metadata(slot_id=slot_id, points=points)
                slots.append(slot)

            metadata = MapMetadata(total_slots=len(slots))
            return SlotCoordinatesData(metadata=metadata, slots=slots)
        finally:
            db.close()

    def generate_batch(
        self,
        num_images: Optional[int] = None,
        output_folder: Optional[Path] = None,
        occupancy_mode: Optional[OccupancyMode] = None,
    ) -> List[Path]:
        """
        Generate a batch of sequential parking occupancy images.
        Returns list of generated output file paths.
        """
        n_images = num_images if num_images is not None else self.config.num_images
        out_dir = Path(output_folder) if output_folder else self.config.output_folder
        occ_mode = occupancy_mode if occupancy_mode else self.config.occupancy_mode

        out_dir.mkdir(parents=True, exist_ok=True)
        generated_paths: List[Path] = []

        logger.info("==================================================")
        logger.info(f"Starting Batch Placement Generation ({n_images} images)")
        logger.info(f"Occupancy Mode: {occ_mode.value if hasattr(occ_mode, 'value') else occ_mode}")
        logger.info(f"Output Directory: {out_dir}")
        logger.info("==================================================")

        for i in range(1, n_images + 1):
            # 1. Sample occupied slots
            occupied_slots = self.occupancy_manager.sample_occupied_slots(
                slots=self.slot_data.slots,
                mode=occ_mode,
                custom_pct=self.config.custom_occupancy_pct,
            )

            # 2. Transform vehicles for each occupied slot
            transformed_vehicles: List[TransformedVehicle] = []
            for slot in occupied_slots:
                template = self.template_loader.get_random_template()

                # Optionally apply color variation
                if self.config.enable_color_augmentation:
                    veh_img = VehicleTemplateLoader.augment_color(template.image)
                else:
                    veh_img = template.image.copy()

                transformed = SlotVehicleTransformer.transform_vehicle(
                    slot=slot,
                    template=template,
                    vehicle_image=veh_img,
                    canvas_width=self.composer.width,
                    canvas_height=self.composer.height,
                )
                transformed_vehicles.append(transformed)

            # 3. Composite frame
            composite_img, _ = self.composer.composite_frame(transformed_vehicles)

            # 4. Save sequential image file
            filename_stem = f"{self.config.filename_prefix}{i:0{self.config.filename_digits}d}"
            filename = f"{filename_stem}.png"
            out_filepath = out_dir / filename

            if self.config.output_format.upper() in ["JPG", "JPEG"]:
                rgb_img = composite_img.convert("RGB")
                rgb_img.save(out_filepath.with_suffix(".jpg"), "JPEG", quality=95)
                out_filepath = out_filepath.with_suffix(".jpg")
            else:
                composite_img.save(out_filepath, "PNG")

            generated_paths.append(out_filepath)

            # 5. Automatically write matching YOLO annotation file (.txt)
            try:
                from yolo_label_generator.bbox_calculator import YOLOAnnotation
                from yolo_label_generator.label_generator import YOLOLabelGenerator
                from yolo_label_generator.config import DEFAULT_LABELS_DIR

                yolo_generator = YOLOLabelGenerator()
                yolo_anns = [
                    YOLOAnnotation(
                        class_id=0,
                        x_center=veh.yolo_bbox[0],
                        y_center=veh.yolo_bbox[1],
                        width=veh.yolo_bbox[2],
                        height=veh.yolo_bbox[3],
                    )
                    for veh in transformed_vehicles
                ]
                lbl_path = DEFAULT_LABELS_DIR / f"{filename_stem}.txt"
                yolo_generator.write_label_file(lbl_path, yolo_anns)
            except Exception as label_err:
                logger.warning(f"Could not auto-write label for '{filename_stem}': {label_err}")

            if i % 5 == 0 or i == n_images:
                logger.info(
                    f"[{i}/{n_images}] Generated '{out_filepath.name}' & label '{filename_stem}.txt' with {len(occupied_slots)} vehicles."
                )

        logger.info("==================================================")
        logger.info(f"Batch Placement Generation Complete! Generated {len(generated_paths)} images.")
        logger.info("==================================================")

        return generated_paths
