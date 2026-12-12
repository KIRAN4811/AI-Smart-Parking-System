"""
Dataset visualizer generating preview images and distribution charts using matplotlib.
"""

import cv2
import logging
from pathlib import Path
from typing import Optional, List
import matplotlib
matplotlib.use("Agg")  # Non-interactive backend
import matplotlib.pyplot as plt

from yolo_label_generator.visualizer import LabelVisualizer
from yolo_label_generator.config import YOLOConfig
from .config import DatasetConfig
from .analyzer import DatasetSummary

logger = logging.getLogger(__name__)


class DatasetVisualizer:
    """
    Renders sample dataset preview images and matplotlib distribution charts.
    """

    def __init__(self, config: Optional[DatasetConfig] = None):
        self.config = config or DatasetConfig()
        y_cfg = YOLOConfig(
            images_dir=self.config.source_images_dir,
            labels_dir=self.config.source_labels_dir,
            preview_dir=self.config.preview_dir / "preview_samples",
            class_mapping=self.config.class_mapping,
        )
        self.label_visualizer = LabelVisualizer(config=y_cfg)

    def generate_previews_and_charts(
        self,
        summary: DatasetSummary,
        preview_dir: Optional[Path] = None,
        dataset_dir: Optional[Path] = None,
    ) -> List[Path]:
        """
        Generate preview sample images and distribution charts.
        Returns list of created preview file paths.
        """
        prv_dir = Path(preview_dir) if preview_dir else self.config.preview_dir
        tgt_dir = Path(dataset_dir) if dataset_dir else self.config.target_dataset_dir

        prv_dir.mkdir(parents=True, exist_ok=True)
        samples_dir = prv_dir / "preview_samples"
        samples_dir.mkdir(parents=True, exist_ok=True)

        generated_files: List[Path] = []

        # 1. Generate sample preview images from train split
        train_img_folder = tgt_dir / "train" / "images"
        train_lbl_folder = tgt_dir / "train" / "labels"

        if train_img_folder.exists():
            sample_imgs = sorted(list(train_img_folder.glob("*.png")) + list(train_img_folder.glob("*.jpg")))[:5]
            for img_p in sample_imgs:
                lbl_p = train_lbl_folder / f"{img_p.stem}.txt"
                out_p = samples_dir / f"preview_{img_p.name}"
                if self.label_visualizer.draw_preview_image(img_p, lbl_p, out_p):
                    generated_files.append(out_p)

        # 2. Render Class Distribution Chart
        if summary.class_distribution:
            chart_path = prv_dir / "class_distribution.png"
            plt.figure(figsize=(6, 4))
            classes = list(summary.class_distribution.keys())
            counts = list(summary.class_distribution.values())

            plt.bar(classes, counts, color="#3B82F6")
            plt.title("YOLO Class Distribution")
            plt.xlabel("Class Name")
            plt.ylabel("Annotation Count")
            plt.grid(axis="y", linestyle="--", alpha=0.7)
            plt.tight_layout()
            plt.savefig(chart_path, dpi=150)
            plt.close()
            generated_files.append(chart_path)

        # 3. Render Occupancy Distribution Chart
        chart_path_occ = prv_dir / "occupancy_distribution.png"
        plt.figure(figsize=(6, 4))
        splits = ["Train", "Validation", "Test"]
        split_counts = [summary.train_images, summary.valid_images, summary.test_images]

        plt.bar(splits, split_counts, color=["#10B981", "#F59E0B", "#EF4444"])
        plt.title("Dataset Split Distribution (70 / 20 / 10)")
        plt.xlabel("Split Category")
        plt.ylabel("Image Count")
        plt.grid(axis="y", linestyle="--", alpha=0.7)
        plt.tight_layout()
        plt.savefig(chart_path_occ, dpi=150)
        plt.close()
        generated_files.append(chart_path_occ)

        logger.info(f"Generated {len(generated_files)} preview artifacts in '{prv_dir}'")
        return generated_files
