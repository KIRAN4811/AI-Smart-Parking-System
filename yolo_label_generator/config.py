"""
Configuration settings for Automatic YOLO Label Generation System.
"""

from pathlib import Path
from typing import Dict, List, Optional
from pydantic import BaseModel, Field, ConfigDict

# Base Directory Paths
BASE_DIR = Path(__file__).resolve().parent.parent
DEFAULT_IMAGES_DIR = BASE_DIR / "outputs" / "placed_images"
DEFAULT_LABELS_DIR = BASE_DIR / "outputs" / "yolo_labels"
DEFAULT_PREVIEW_DIR = BASE_DIR / "outputs" / "preview_labels"
DEFAULT_REPORT_PATH = BASE_DIR / "outputs" / "dataset_quality_report.json"

# Default Class Mapping (0 = vehicle)
DEFAULT_CLASS_MAPPING: Dict[int, str] = {
    0: "vehicle"
}

# Image extensions supported
DEFAULT_IMAGE_EXTENSIONS: List[str] = [".png", ".jpg", ".jpeg"]


class YOLOConfig(BaseModel):
    """
    Configuration options for YOLO label generation, validation, dataset integrity checking,
    and visualization. All settings can be altered via configuration without code changes.
    """
    model_config = ConfigDict(arbitrary_types_allowed=True)

    images_dir: Path = Field(default=DEFAULT_IMAGES_DIR)
    labels_dir: Path = Field(default=DEFAULT_LABELS_DIR)
    preview_dir: Path = Field(default=DEFAULT_PREVIEW_DIR)
    report_path: Path = Field(default=DEFAULT_REPORT_PATH)

    class_mapping: Dict[int, str] = Field(default_factory=lambda: DEFAULT_CLASS_MAPPING.copy())
    image_extensions: List[str] = Field(default_factory=lambda: DEFAULT_IMAGE_EXTENSIONS.copy())

    strict_validation: bool = Field(default=True, description="Automatically reject invalid annotations")
    debug_mode: bool = Field(default=False, description="Save preview images with drawn bboxes")
    random_seed: Optional[int] = Field(default=None, description="Random seed for reproducible operations")
