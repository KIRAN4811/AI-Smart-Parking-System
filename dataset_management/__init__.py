"""
Synthetic Dataset Management System
====================================

Production-level synthetic dataset manager for organizing, validating,
splitting (70% train / 20% val / 10% test), analyzing, and preparing
datasets compatible with Ultralytics YOLOv11.
"""

from .config import DatasetConfig
from .validator import DatasetValidator, ValidatedPair
from .splitter import DatasetSplitter, SplitResult
from .manager import DatasetManager
from .yaml_generator import YAMLGenerator
from .analyzer import DatasetAnalyzer, DatasetSummary
from .visualizer import DatasetVisualizer

__version__ = "1.0.0"

__all__ = [
    "DatasetConfig",
    "DatasetValidator",
    "ValidatedPair",
    "DatasetSplitter",
    "SplitResult",
    "DatasetManager",
    "YAMLGenerator",
    "DatasetAnalyzer",
    "DatasetSummary",
    "DatasetVisualizer",
]
