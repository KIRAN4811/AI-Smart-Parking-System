"""
Configuration settings for Intelligent Vehicle Placement Engine.
"""

from enum import Enum
from pathlib import Path
from typing import Optional, Tuple, Dict
from pydantic import BaseModel, Field, ConfigDict

# Base Directory Paths
BASE_DIR = Path(__file__).resolve().parent.parent
DEFAULT_MAP_PATH = BASE_DIR / "parking_map.png"
DEFAULT_JSON_PATH = BASE_DIR / "slot_coordinates.json"
DEFAULT_VEHICLE_FOLDER = BASE_DIR / "vehicle_images"
DEFAULT_OUTPUT_FOLDER = BASE_DIR / "outputs" / "placed_images"


class OccupancyMode(str, Enum):
    VERY_LOW = "VERY_LOW"        # 5% - 15%
    LOW = "LOW"                  # 20% - 35%
    MEDIUM = "MEDIUM"            # 40% - 60%
    HIGH = "HIGH"                # 65% - 85%
    NEARLY_FULL = "NEARLY_FULL"  # 90% - 100%
    RANDOM = "RANDOM"            # 5% - 100%


OCCUPANCY_RANGES: Dict[OccupancyMode, Tuple[float, float]] = {
    OccupancyMode.VERY_LOW: (0.05, 0.15),
    OccupancyMode.LOW: (0.20, 0.35),
    OccupancyMode.MEDIUM: (0.40, 0.60),
    OccupancyMode.HIGH: (0.65, 0.85),
    OccupancyMode.NEARLY_FULL: (0.90, 1.00),
    OccupancyMode.RANDOM: (0.05, 1.00),
}


class PlacementConfig(BaseModel):
    """
    Configurable options for vehicle placement generation.
    All parameters can be modified without altering source code.
    """
    model_config = ConfigDict(arbitrary_types_allowed=True)

    parking_map_path: Path = Field(default=DEFAULT_MAP_PATH)
    slot_coordinates_path: Path = Field(default=DEFAULT_JSON_PATH)
    vehicle_folder: Path = Field(default=DEFAULT_VEHICLE_FOLDER)
    output_folder: Path = Field(default=DEFAULT_OUTPUT_FOLDER)
    num_images: int = Field(default=10, ge=1, description="Number of images to generate")
    occupancy_mode: OccupancyMode = Field(default=OccupancyMode.MEDIUM)
    custom_occupancy_pct: Optional[float] = Field(
        default=None, ge=0.0, le=100.0, description="Optional fixed percentage (0-100)"
    )
    random_seed: Optional[int] = Field(default=None, description="Random seed for reproducibility")
    enable_color_augmentation: bool = Field(
        default=True, description="Enable random color variation on vehicle templates"
    )
    filename_prefix: str = Field(default="")
    filename_digits: int = Field(default=6, description="Sequential digit padding (e.g. 000001.png)")
    output_format: str = Field(default="PNG", description="Output format: PNG or JPEG")
