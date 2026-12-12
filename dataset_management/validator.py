"""
Image and YOLO label integrity validator.
"""

import logging
from pathlib import Path
from typing import List, Tuple, Dict, Optional
from dataclasses import dataclass, field
from PIL import Image

from yolo_label_generator.bbox_calculator import BoundingBoxCalculator
from yolo_label_generator.validator import AnnotationValidator
from .config import DatasetConfig

logger = logging.getLogger(__name__)


@dataclass
class ValidatedPair:
    stem: str
    image_path: Path
    label_path: Path
    is_valid: bool
    warnings: List[str] = field(default_factory=list)
    errors: List[str] = field(default_factory=list)


class DatasetValidator:
    """
    Validates images and label files for readability, formatting, non-zero sizes,
    and 1-to-1 integrity prior to dataset splitting.
    """

    def __init__(self, config: Optional[DatasetConfig] = None):
        self.config = config or DatasetConfig()
        self.ann_validator = AnnotationValidator(class_mapping=self.config.class_mapping)

    def validate_pair(self, image_path: Path, label_path: Path) -> ValidatedPair:
        """Validate a single image and label file pair."""
        stem = image_path.stem
        warnings: List[str] = []
        errors: List[str] = []

        # 1. Image Check
        if not image_path.exists() or image_path.stat().st_size == 0:
            errors.append(f"Image missing or empty: {image_path.name}")
        else:
            try:
                with Image.open(image_path) as img:
                    img.verify()
            except Exception as ex:
                errors.append(f"Corrupt image file: {image_path.name} ({ex})")

        # 2. Label Check
        if not label_path.exists():
            errors.append(f"Matching label missing: {label_path.name}")
        else:
            try:
                with open(label_path, "r", encoding="utf-8") as f:
                    for line_idx, line in enumerate(f, 1):
                        line_str = line.strip()
                        if not line_str:
                            continue
                        ann = BoundingBoxCalculator.parse_yolo_string(line_str)
                        if not ann:
                            errors.append(f"Malformed YOLO annotation line {line_idx} in {label_path.name}")
                            continue

                        val_res = self.ann_validator.validate_annotation(ann)
                        if not val_res.is_valid:
                            errors.append(f"Invalid annotation in {label_path.name}: {'; '.join(val_res.errors)}")
            except Exception as ex:
                errors.append(f"Unreadable label file: {label_path.name} ({ex})")

        is_valid = len(errors) == 0
        return ValidatedPair(
            stem=stem,
            image_path=image_path,
            label_path=label_path,
            is_valid=is_valid,
            warnings=warnings,
            errors=errors,
        )

    def validate_dataset(
        self,
        images_dir: Optional[Path] = None,
        labels_dir: Optional[Path] = None,
    ) -> Tuple[List[ValidatedPair], List[ValidatedPair]]:
        """
        Scan images and labels directories and return (valid_pairs, rejected_pairs).
        """
        img_dir = Path(images_dir) if images_dir else self.config.source_images_dir
        lbl_dir = Path(labels_dir) if labels_dir else self.config.source_labels_dir

        if not img_dir.exists():
            logger.error(f"Source images directory missing at '{img_dir}'")
            return [], []

        image_files = sorted(
            [p for p in img_dir.glob("*") if p.suffix.lower() in [".png", ".jpg", ".jpeg"]]
        )

        valid_pairs: List[ValidatedPair] = []
        rejected_pairs: List[ValidatedPair] = []

        for img_p in image_files:
            lbl_p = lbl_dir / f"{img_p.stem}.txt"
            pair_res = self.validate_pair(img_p, lbl_p)
            if pair_res.is_valid:
                valid_pairs.append(pair_res)
            else:
                rejected_pairs.append(pair_res)
                logger.warning(f"Rejected pair '{img_p.stem}': {'; '.join(pair_res.errors)}")

        logger.info(f"Dataset Validation Complete: {len(valid_pairs)} valid, {len(rejected_pairs)} rejected.")
        return valid_pairs, rejected_pairs
