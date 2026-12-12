"""
Dataset statistical analyzer and summary report generator.
"""

import json
import logging
from pathlib import Path
from typing import Dict, List, Optional
from dataclasses import dataclass, field, asdict
from datetime import datetime, timezone
from PIL import Image

from yolo_label_generator.bbox_calculator import BoundingBoxCalculator
from .config import DatasetConfig

logger = logging.getLogger(__name__)


@dataclass
class DatasetSummary:
    total_images: int = 0
    train_images: int = 0
    valid_images: int = 0
    test_images: int = 0
    total_labels: int = 0
    total_bounding_boxes: int = 0
    avg_vehicles_per_image: float = 0.0
    min_occupancy: int = 0
    max_occupancy: int = 0
    avg_occupancy_percentage: float = 0.0
    class_distribution: Dict[str, int] = field(default_factory=dict)
    occupancy_histogram: Dict[str, int] = field(default_factory=dict)
    rejected_samples: int = 0
    dataset_size_mb: float = 0.0
    avg_resolution: str = "1254 x 1254"
    report_timestamp: str = field(default_factory=lambda: datetime.now(timezone.utc).isoformat())


class DatasetAnalyzer:
    """
    Computes statistical analysis and exports dataset_summary.json and dataset_version.json.
    """

    def __init__(self, config: Optional[DatasetConfig] = None):
        self.config = config or DatasetConfig()

    def analyze_dataset(
        self,
        dataset_dir: Optional[Path] = None,
        rejected_count: int = 0,
        total_slots: int = 50,
    ) -> DatasetSummary:
        """
        Scan dataset hierarchy and return DatasetSummary object and dataset_version.json.
        """
        tgt_dir = Path(dataset_dir) if dataset_dir else self.config.target_dataset_dir
        summary = DatasetSummary(rejected_samples=rejected_count)

        counts = {}
        for split in ["train", "valid", "test"]:
            img_folder = tgt_dir / split / "images"
            if img_folder.exists():
                imgs = list(img_folder.glob("*.png")) + list(img_folder.glob("*.jpg"))
                counts[split] = len(imgs)
            else:
                counts[split] = 0

        summary.train_images = counts["train"]
        summary.valid_images = counts["valid"]
        summary.test_images = counts["test"]
        summary.total_images = sum(counts.values())

        # Scan labels & calculate bounding boxes and occupancy levels
        class_dist: Dict[str, int] = {name: 0 for name in self.config.class_mapping.values()}
        counts_per_img: List[int] = []
        occupancy_histogram: Dict[str, int] = {
            "VERY_LOW": 0,
            "LOW": 0,
            "MEDIUM": 0,
            "HIGH": 0,
            "NEARLY_FULL": 0
        }

        total_bytes = 0

        for split in ["train", "valid", "test"]:
            lbl_folder = tgt_dir / split / "labels"
            img_folder = tgt_dir / split / "images"

            if lbl_folder.exists():
                lbl_files = list(lbl_folder.glob("*.txt"))
                summary.total_labels += len(lbl_files)

                for lf in lbl_files:
                    total_bytes += lf.stat().st_size
                    box_cnt = 0
                    with open(lf, "r", encoding="utf-8") as f:
                        for line in f:
                            ann = BoundingBoxCalculator.parse_yolo_string(line)
                            if ann:
                                box_cnt += 1
                                cname = self.config.class_mapping.get(ann.class_id, f"class_{ann.class_id}")
                                class_dist[cname] = class_dist.get(cname, 0) + 1
                    counts_per_img.append(box_cnt)

                    # Classify into occupancy histogram
                    occ_pct = (box_cnt / float(total_slots)) if total_slots > 0 else 0.0
                    if occ_pct <= 0.15:
                        occupancy_histogram["VERY_LOW"] += 1
                    elif occ_pct <= 0.35:
                        occupancy_histogram["LOW"] += 1
                    elif occ_pct <= 0.60:
                        occupancy_histogram["MEDIUM"] += 1
                    elif occ_pct <= 0.85:
                        occupancy_histogram["HIGH"] += 1
                    else:
                        occupancy_histogram["NEARLY_FULL"] += 1

            if img_folder.exists():
                for imf in img_folder.glob("*"):
                    total_bytes += imf.stat().st_size

        summary.total_bounding_boxes = sum(counts_per_img)
        summary.class_distribution = class_dist
        summary.occupancy_histogram = occupancy_histogram
        summary.dataset_size_mb = round(total_bytes / (1024.0 * 1024.0), 2)

        if counts_per_img:
            summary.avg_vehicles_per_image = round(sum(counts_per_img) / float(len(counts_per_img)), 2)
            summary.min_occupancy = min(counts_per_img)
            summary.max_occupancy = max(counts_per_img)
            if total_slots > 0:
                summary.avg_occupancy_percentage = round((summary.avg_vehicles_per_image / float(total_slots)) * 100.0, 2)

        # Save JSON Summary
        out_json_path = tgt_dir / "dataset_summary.json"
        with open(out_json_path, "w", encoding="utf-8") as f:
            json.dump(asdict(summary), f, indent=4)

        # Save Version Metadata JSON
        version_data = {
            "dataset_version": "V1.0",
            "generation_date": datetime.now(timezone.utc).isoformat(),
            "image_count": summary.total_images,
            "label_count": summary.total_labels,
            "total_bounding_boxes": summary.total_bounding_boxes,
            "generator_version": "1.0.0",
            "parking_map_version": "1.0.0",
            "calibration_version": "1.0.0",
            "status": "OPTIMIZED_AND_READY"
        }
        out_version_path = tgt_dir / "dataset_version.json"
        with open(out_version_path, "w", encoding="utf-8") as f:
            json.dump(version_data, f, indent=4)

        logger.info(f"Saved dataset summary JSON report to '{out_json_path}'")
        logger.info(f"Saved dataset version metadata JSON to '{out_version_path}'")
        return summary
