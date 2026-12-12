"""
Configuration settings for Synthetic Dataset Management System.
"""

from pathlib import Path
from typing import Dict, List, Optional
from pydantic import BaseModel, Field, ConfigDict

# Base Directory Paths
BASE_DIR = Path(__file__).resolve().parent.parent
DEFAULT_SOURCE_IMAGES_DIR = BASE_DIR / "outputs" / "placed_images"
DEFAULT_SOURCE_LABELS_DIR = BASE_DIR / "outputs" / "yolo_labels"
DEFAULT_TARGET_DATASET_DIR = BASE_DIR / "Dataset" / "YOLO_Dataset"
DEFAULT_PREVIEW_DIR = BASE_DIR / "dataset_preview"

# Default Class Mapping
DEFAULT_CLASS_MAPPING: Dict[int, str] = {
    0: "vehicle"
}


class DatasetConfig(BaseModel):
    """
    Configurable options for dataset management, splitting, validation,
    YAML generation, and visualization.
    """
    model_config = ConfigDict(arbitrary_types_allowed=True)

    source_images_dir: Path = Field(default=DEFAULT_SOURCE_IMAGES_DIR)
    source_labels_dir: Path = Field(default=DEFAULT_SOURCE_LABELS_DIR)
    target_dataset_dir: Path = Field(default=DEFAULT_TARGET_DATASET_DIR)
    preview_dir: Path = Field(default=DEFAULT_PREVIEW_DIR)

    train_ratio: float = Field(default=0.70, ge=0.0, le=1.0, description="Train set ratio (70%)")
    valid_ratio: float = Field(default=0.20, ge=0.0, le=1.0, description="Validation set ratio (20%)")
    test_ratio: float = Field(default=0.10, ge=0.0, le=1.0, description="Test set ratio (10%)")

    random_seed: Optional[int] = Field(default=42, description="Random seed for reproducible split")
    class_mapping: Dict[int, str] = Field(default_factory=lambda: DEFAULT_CLASS_MAPPING.copy())

    strict_validation: bool = Field(default=True, description="Filter out invalid or corrupt samples")
    copy_files: bool = Field(default=True, description="Copy files into dataset hierarchy (vs symlink)")
