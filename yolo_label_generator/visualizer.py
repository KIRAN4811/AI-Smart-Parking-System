"""
Debug visualizer rendering preview images with drawn YOLO bounding boxes and class labels.
"""

import cv2
import logging
from pathlib import Path
from typing import List, Optional
from .config import YOLOConfig
from .bbox_calculator import BoundingBoxCalculator, YOLOAnnotation

logger = logging.getLogger(__name__)


class LabelVisualizer:
    """
    Renders debug preview images showing bounding boxes, class names, and annotation centers.
    Saves previews in outputs/preview_labels/.
    """

    def __init__(self, config: Optional[YOLOConfig] = None):
        self.config = config or YOLOConfig()

    def draw_preview_image(
        self,
        image_path: Path,
        label_path: Path,
        output_preview_path: Path,
    ) -> bool:
        """
        Draw bounding boxes and class labels from a YOLO .txt file onto image_path
        and save to output_preview_path.
        """
        image_path = Path(image_path)
        label_path = Path(label_path)
        output_preview_path = Path(output_preview_path)

        if not image_path.exists():
            logger.error(f"Image not found at '{image_path}'")
            return False

        img = cv2.imread(str(image_path))
        if img is None:
            logger.error(f"Failed to read image at '{image_path}'")
            return False

        h, w = img.shape[:2]

        annotations: List[YOLOAnnotation] = []
        if label_path.exists():
            with open(label_path, "r", encoding="utf-8") as f:
                for line in f:
                    ann = BoundingBoxCalculator.parse_yolo_string(line)
                    if ann:
                        annotations.append(ann)

        # Draw annotations
        for ann in annotations:
            xmin, ymin, xmax, ymax = ann.to_pixel_bbox(w, h)
            pt1 = (int(round(xmin)), int(round(ymin)))
            pt2 = (int(round(xmax)), int(round(ymax)))

            # Box color (Green BGR)
            color = (0, 255, 0)
            cv2.rectangle(img, pt1, pt2, color, 2)

            # Class badge
            class_name = self.config.class_mapping.get(ann.class_id, f"class_{ann.class_id}")
            text = f"{class_name} ({ann.class_id})"

            (tw, th), _ = cv2.getTextSize(text, cv2.FONT_HERSHEY_SIMPLEX, 0.45, 1)
            badge_pt1 = (pt1[0], max(0, pt1[1] - th - 6))
            badge_pt2 = (pt1[0] + tw + 6, max(th + 6, pt1[1]))

            cv2.rectangle(img, badge_pt1, badge_pt2, color, -1)
            cv2.putText(
                img,
                text,
                (pt1[0] + 3, max(th, pt1[1] - 3)),
                cv2.FONT_HERSHEY_SIMPLEX,
                0.45,
                (0, 0, 0),
                1,
                cv2.LINE_AA,
            )

        output_preview_path.parent.mkdir(parents=True, exist_ok=True)
        cv2.imwrite(str(output_preview_path), img)
        return True

    def generate_all_previews(
        self,
        images_dir: Optional[Path] = None,
        labels_dir: Optional[Path] = None,
        preview_dir: Optional[Path] = None,
    ) -> int:
        """Generate debug preview images for all matching image/label pairs."""
        img_dir = Path(images_dir) if images_dir else self.config.images_dir
        lbl_dir = Path(labels_dir) if labels_dir else self.config.labels_dir
        prv_dir = Path(preview_dir) if preview_dir else self.config.preview_dir

        prv_dir.mkdir(parents=True, exist_ok=True)
        count = 0

        for img_path in sorted(img_dir.glob("*.png")):
            lbl_path = lbl_dir / f"{img_path.stem}.txt"
            out_preview_path = prv_dir / f"preview_{img_path.name}"

            if self.draw_preview_image(img_path, lbl_path, out_preview_path):
                count += 1

        logger.info(f"Generated {count} debug preview images in '{prv_dir}'")
        return count
