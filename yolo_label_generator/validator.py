"""
Automated annotation validator for YOLO bounding boxes.
"""

import math
import logging
from typing import List, Dict, Set, Tuple
from dataclasses import dataclass, field
from .bbox_calculator import YOLOAnnotation

logger = logging.getLogger(__name__)


@dataclass
class ValidationResult:
    is_valid: bool
    warnings: List[str] = field(default_factory=list)
    errors: List[str] = field(default_factory=list)


class AnnotationValidator:
    """
    Automated validator verifying YOLO bounding box normalization, dimensions,
    class IDs, non-NaN values, and deduplication.
    """

    def __init__(self, class_mapping: Dict[int, str]):
        self.class_mapping = class_mapping

    def validate_annotation(self, ann: YOLOAnnotation) -> ValidationResult:
        """Validate a single YOLOAnnotation object."""
        errors: List[str] = []
        warnings: List[str] = []

        # Check 1: Non-NaN / Non-Inf
        for field_name, val in [
            ("x_center", ann.x_center),
            ("y_center", ann.y_center),
            ("width", ann.width),
            ("height", ann.height),
        ]:
            if math.isnan(val) or math.isinf(val):
                errors.append(f"{field_name} is NaN or Inf ({val}).")

        if errors:
            return ValidationResult(is_valid=False, warnings=warnings, errors=errors)

        # Check 2: Valid Class ID
        if ann.class_id not in self.class_mapping:
            errors.append(f"Invalid class_id {ann.class_id} (not in configured class mapping).")

        # Check 3: Bounds [0, 1]
        if not (0.0 <= ann.x_center <= 1.0):
            errors.append(f"x_center out of bounds ({ann.x_center:.4f} not in [0.0, 1.0]).")
        if not (0.0 <= ann.y_center <= 1.0):
            errors.append(f"y_center out of bounds ({ann.y_center:.4f} not in [0.0, 1.0]).")

        # Check 4: Positive dimensions
        if ann.width <= 0.0:
            errors.append(f"width must be positive ({ann.width:.4f} <= 0).")
        elif ann.width > 1.0:
            errors.append(f"width out of bounds ({ann.width:.4f} > 1.0).")

        if ann.height <= 0.0:
            errors.append(f"height must be positive ({ann.height:.4f} <= 0).")
        elif ann.height > 1.0:
            errors.append(f"height out of bounds ({ann.height:.4f} > 1.0).")

        # Check 5: Extremely small bounding box warning
        if ann.width < 0.005 or ann.height < 0.005:
            warnings.append(f"Bounding box is unusually tiny ({ann.width:.4f} x {ann.height:.4f}).")

        is_valid = len(errors) == 0
        return ValidationResult(is_valid=is_valid, warnings=warnings, errors=errors)

    def validate_and_deduplicate_set(
        self, annotations: List[YOLOAnnotation]
    ) -> Tuple[List[YOLOAnnotation], int]:
        """
        Validate a list of annotations for a single image, removing invalid or duplicate boxes.
        Returns: (valid_unique_annotations, rejected_count)
        """
        valid_anns: List[YOLOAnnotation] = []
        seen_keys: Set[Tuple[int, float, float, float, float]] = set()
        rejected_count = 0

        for ann in annotations:
            res = self.validate_annotation(ann)
            if not res.is_valid:
                rejected_count += 1
                logger.warning(f"Rejected invalid annotation: {'; '.join(res.errors)}")
                continue

            # Deduplication key rounded to 4 decimal places
            key = (
                ann.class_id,
                round(ann.x_center, 4),
                round(ann.y_center, 4),
                round(ann.width, 4),
                round(ann.height, 4),
            )

            if key in seen_keys:
                rejected_count += 1
                logger.warning(f"Rejected duplicate annotation: {ann.to_yolo_string()}")
                continue

            seen_keys.add(key)
            valid_anns.append(ann)

        return valid_anns, rejected_count
