"""
Dataset 1-to-1 consistency and integrity checker.
"""

import logging
from pathlib import Path
from typing import List, Set, Optional
from dataclasses import dataclass, field
from .config import YOLOConfig

logger = logging.getLogger(__name__)


@dataclass
class ConsistencyReport:
    total_images: int = 0
    total_labels: int = 0
    matched_pairs: int = 0
    missing_labels: List[str] = field(default_factory=list)
    orphan_labels: List[str] = field(default_factory=list)
    is_dataset_valid: bool = False


class DatasetConsistencyChecker:
    """
    Verifies 1-to-1 parity between generated images and YOLO label text files.
    """

    def __init__(self, config: Optional[YOLOConfig] = None):
        self.config = config or YOLOConfig()

    def check_consistency(
        self,
        images_dir: Optional[Path] = None,
        labels_dir: Optional[Path] = None,
    ) -> ConsistencyReport:
        """
        Verify every image has exactly one matching label file and vice-versa.
        """
        img_dir = Path(images_dir) if images_dir else self.config.images_dir
        lbl_dir = Path(labels_dir) if labels_dir else self.config.labels_dir

        report = ConsistencyReport()

        if not img_dir.exists():
            logger.error(f"Images directory missing at '{img_dir}'")
            return report

        if not lbl_dir.exists():
            logger.error(f"Labels directory missing at '{lbl_dir}'")
            return report

        # Find all images
        image_files = []
        for ext in self.config.image_extensions:
            image_files.extend(list(img_dir.glob(f"*{ext}")))
            image_files.extend(list(img_dir.glob(f"*{ext.upper()}")))

        image_files = sorted(list(set(image_files)))
        label_files = sorted(list(lbl_dir.glob("*.txt")))

        report.total_images = len(image_files)
        report.total_labels = len(label_files)

        img_stems = {p.stem: p for p in image_files}
        lbl_stems = {p.stem: p for p in label_files}

        # Check matched pairs
        all_stems = set(img_stems.keys()).union(set(lbl_stems.keys()))
        matched = 0

        for stem in sorted(all_stems):
            has_img = stem in img_stems
            has_lbl = stem in lbl_stems

            if has_img and has_lbl:
                matched += 1
            elif has_img and not has_lbl:
                report.missing_labels.append(img_stems[stem].name)
            elif has_lbl and not has_img:
                report.orphan_labels.append(lbl_stems[stem].name)

        report.matched_pairs = matched
        report.is_dataset_valid = (
            len(report.missing_labels) == 0
            and len(report.orphan_labels) == 0
            and report.total_images > 0
            and report.total_images == report.total_labels
        )

        logger.info(
            f"Consistency Check Results: Total Images={report.total_images}, "
            f"Total Labels={report.total_labels}, Matched={report.matched_pairs}, "
            f"Missing Labels={len(report.missing_labels)}, Orphan Labels={len(report.orphan_labels)}"
        )

        return report
