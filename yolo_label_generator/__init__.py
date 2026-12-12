"""
Automatic YOLO Label Generation System
======================================

Automatic, production-grade YOLO label generator compatible with Ultralytics YOLOv11.
Includes bounding box calculation, annotation validation, dataset consistency checking,
debug visualizer, and quality report generation.
"""

from .config import YOLOConfig, DEFAULT_CLASS_MAPPING
from .bbox_calculator import BoundingBoxCalculator, YOLOAnnotation
from .validator import AnnotationValidator, ValidationResult
from .label_generator import YOLOLabelGenerator
from .dataset_checker import DatasetConsistencyChecker, ConsistencyReport
from .visualizer import LabelVisualizer
from .reporter import QualityReporter, DatasetQualitySummary

__version__ = "1.0.0"

__all__ = [
    "YOLOConfig",
    "DEFAULT_CLASS_MAPPING",
    "BoundingBoxCalculator",
    "YOLOAnnotation",
    "AnnotationValidator",
    "ValidationResult",
    "YOLOLabelGenerator",
    "DatasetConsistencyChecker",
    "ConsistencyReport",
    "LabelVisualizer",
    "QualityReporter",
    "DatasetQualitySummary",
]
