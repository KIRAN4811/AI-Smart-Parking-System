"""
YOLO label file generator and writer.
"""

import logging
from pathlib import Path
from typing import List, Optional, Tuple
from .config import YOLOConfig
from .bbox_calculator import YOLOAnnotation
from .validator import AnnotationValidator

logger = logging.getLogger(__name__)


class YOLOLabelGenerator:
    """
    Generates and writes official Ultralytics YOLO format text label files (.txt).
    """

    def __init__(self, config: Optional[YOLOConfig] = None):
        self.config = config or YOLOConfig()
        self.validator = AnnotationValidator(class_mapping=self.config.class_mapping)

    def write_label_file(
        self,
        output_txt_path: Path,
        annotations: List[YOLOAnnotation],
    ) -> Tuple[bool, int]:
        """
        Validate, deduplicate, and write a single image's YOLO annotation text file.
        Returns: (success_flag, rejected_count)
        """
        output_txt_path = Path(output_txt_path)
        output_txt_path.parent.mkdir(parents=True, exist_ok=True)

        if self.config.strict_validation:
            valid_anns, rejected_count = self.validator.validate_and_deduplicate_set(annotations)
        else:
            valid_anns = annotations
            rejected_count = 0

        lines = [ann.to_yolo_string() for ann in valid_anns]

        try:
            with open(output_txt_path, "w", encoding="utf-8") as f:
                if lines:
                    f.write("\n".join(lines) + "\n")
                else:
                    f.write("")  # Create empty file for negative samples

            return True, rejected_count

        except Exception as e:
            logger.error(f"Failed to write YOLO label file '{output_txt_path}': {e}")
            return False, rejected_count
