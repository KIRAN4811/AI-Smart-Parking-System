"""
Quality report generator for dataset annotations and occupancy statistics.
"""

import json
import time
import logging
from pathlib import Path
from typing import Dict, List, Optional
from dataclasses import dataclass, field, asdict
from datetime import datetime, timezone

from .config import YOLOConfig
from .bbox_calculator import BoundingBoxCalculator
from .dataset_checker import DatasetConsistencyChecker

logger = logging.getLogger(__name__)


@dataclass
class DatasetQualitySummary:
    total_images: int = 0
    total_labels: int = 0
    total_bounding_boxes: int = 0
    avg_vehicles_per_image: float = 0.0
    min_occupancy_count: int = 0
    max_occupancy_count: int = 0
    avg_occupancy_percentage: float = 0.0
    class_distribution: Dict[str, int] = field(default_factory=dict)
    missing_labels: List[str] = field(default_factory=list)
    orphan_labels: List[str] = field(default_factory=list)
    processing_time_seconds: float = 0.0
    report_timestamp: str = field(default_factory=lambda: datetime.now(timezone.utc).isoformat())


class QualityReporter:
    """
    Generates dataset summary statistics and exports structured dataset_quality_report.json.
    """

    def __init__(self, config: Optional[YOLOConfig] = None):
        self.config = config or YOLOConfig()
        self.checker = DatasetConsistencyChecker(config=self.config)

    def generate_report(
        self,
        images_dir: Optional[Path] = None,
        labels_dir: Optional[Path] = None,
        report_output_path: Optional[Path] = None,
        total_slots: int = 10,
    ) -> DatasetQualitySummary:
        """
        Scan dataset images and labels to produce statistical summary report.
        """
        start_time = time.time()
        img_dir = Path(images_dir) if images_dir else self.config.images_dir
        lbl_dir = Path(labels_dir) if labels_dir else self.config.labels_dir
        out_path = Path(report_output_path) if report_output_path else self.config.report_path

        consistency = self.checker.check_consistency(img_dir, lbl_dir)

        summary = DatasetQualitySummary(
            total_images=consistency.total_images,
            total_labels=consistency.total_labels,
            missing_labels=consistency.missing_labels,
            orphan_labels=consistency.orphan_labels,
        )

        counts_per_image: List[int] = []
        class_dist: Dict[str, int] = {name: 0 for name in self.config.class_mapping.values()}

        if lbl_dir.exists():
            for label_file in sorted(lbl_dir.glob("*.txt")):
                bbox_count = 0
                with open(label_file, "r", encoding="utf-8") as f:
                    for line in f:
                        ann = BoundingBoxCalculator.parse_yolo_string(line)
                        if ann:
                            bbox_count += 1
                            cls_name = self.config.class_mapping.get(ann.class_id, f"class_{ann.class_id}")
                            class_dist[cls_name] = class_dist.get(cls_name, 0) + 1

                counts_per_image.append(bbox_count)

        summary.total_bounding_boxes = sum(counts_per_image)
        summary.class_distribution = class_dist

        if counts_per_image:
            summary.avg_vehicles_per_image = round(sum(counts_per_image) / float(len(counts_per_image)), 2)
            summary.min_occupancy_count = min(counts_per_image)
            summary.max_occupancy_count = max(counts_per_image)

            if total_slots > 0:
                avg_occ_pct = (summary.avg_vehicles_per_image / float(total_slots)) * 100.0
                summary.avg_occupancy_percentage = round(avg_occ_pct, 2)

        summary.processing_time_seconds = round(time.time() - start_time, 4)

        # Export JSON
        out_path.parent.mkdir(parents=True, exist_ok=True)
        with open(out_path, "w", encoding="utf-8") as f:
            json.dump(asdict(summary), f, indent=4)

        logger.info(f"Saved dataset quality summary report to '{out_path}'")
        return summary

    def print_summary(self, summary: DatasetQualitySummary) -> None:
        """Print clean formatted quality summary statistics to console."""
        print("=========================================================")
        print("DATASET QUALITY & ANNOTATION SUMMARY REPORT")
        print("=========================================================")
        print(f"Report Generated At: {summary.report_timestamp}")
        print(f"Total Images: {summary.total_images}")
        print(f"Total Labels: {summary.total_labels}")
        print(f"Total Bounding Boxes: {summary.total_bounding_boxes}")
        print(f"Avg Vehicles per Image: {summary.avg_vehicles_per_image}")
        print(f"Min / Max Vehicles per Image: {summary.min_occupancy_count} / {summary.max_occupancy_count}")
        print(f"Avg Occupancy Percentage: {summary.avg_occupancy_percentage}%")
        print("---------------------------------------------------------")
        print("Class Distribution:")
        for cls_name, count in summary.class_distribution.items():
            print(f"  - {cls_name}: {count} annotations")
        print("---------------------------------------------------------")
        print(f"Missing Labels: {len(summary.missing_labels)}")
        print(f"Orphan Labels: {len(summary.orphan_labels)}")
        print(f"Processing Execution Time: {summary.processing_time_seconds:.4f}s")
        print("=========================================================")
