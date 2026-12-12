"""
Configuration settings for Parking Slot Calibration System.
"""

from pathlib import Path
from typing import Tuple

# Project Paths
BASE_DIR = Path(__file__).resolve().parent.parent
FRONTEND_MAP_PATH = BASE_DIR / "frontend" / "static" / "images" / "parking_map.png"
DEFAULT_MAP_PATH = FRONTEND_MAP_PATH if FRONTEND_MAP_PATH.exists() else (BASE_DIR / "parking_map.png")
DEFAULT_JSON_PATH = BASE_DIR / "slot_coordinates.json"
DEFAULT_BACKUP_PATH = BASE_DIR / "slot_coordinates.backup.json"
DEFAULT_OUTPUT_IMAGE_PATH = BASE_DIR / "parking_map_calibrated.png"

# Calibration Validation Thresholds
MIN_SLOT_AREA: float = 300.0        # Minimum pixel area for a valid slot
MAX_SLOT_AREA: float = 80000.0      # Maximum pixel area for a valid slot
MIN_CORNER_DISTANCE: float = 5.0    # Minimum pixel separation between points
MIN_ASPECT_RATIO: float = 0.8       # Minimum length/width ratio
MAX_ASPECT_RATIO: float = 5.0       # Maximum length/width ratio

# OpenCV GUI Visual Customization (Colors in BGR format)
COLOR_VALID_LINE: Tuple[int, int, int] = (0, 255, 0)       # Green for valid completed slot
COLOR_INVALID_LINE: Tuple[int, int, int] = (0, 0, 255)     # Red for invalid slot
COLOR_ACTIVE_LINE: Tuple[int, int, int] = (0, 255, 255)    # Yellow for in-progress slot lines
COLOR_POINT_MARKER: Tuple[int, int, int] = (255, 0, 0)     # Blue for selected corner points
COLOR_CENTER_LABEL: Tuple[int, int, int] = (255, 255, 0)   # Cyan for slot number text
COLOR_MAGNIFIER_BORDER: Tuple[int, int, int] = (255, 255, 255) # White border for zoom lens
COLOR_TEXT_BG: Tuple[int, int, int] = (30, 30, 30)         # Dark grey banner background

# GUI Window Settings
WINDOW_TITLE: str = "Parking Slot Calibration System - AI Smart Parking"
MAGNIFIER_WINDOW_TITLE: str = "Zoom Lens (Sub-pixel Precision)"
MAGNIFIER_SIZE: int = 150           # Pixels cropped around cursor
MAGNIFIER_ZOOM: float = 2.5          # Zoom scale factor
DEFAULT_ZOOM_LEVEL: float = 1.0     # Full canvas display scale factor

# Hotkey Commands
KEY_UNDO: str = "u"
KEY_RESET: str = "r"
KEY_SKIP: str = "s"
KEY_SAVE: str = "q"
KEY_ZOOM_IN: str = "z"
KEY_ZOOM_OUT: str = "x"
