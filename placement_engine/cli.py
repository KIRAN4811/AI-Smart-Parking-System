"""
Command Line Interface (CLI) for Intelligent Vehicle Placement Engine.
"""

import argparse
import sys
import logging
from pathlib import Path

from .config import (
    PlacementConfig,
    OccupancyMode,
    DEFAULT_MAP_PATH,
    DEFAULT_JSON_PATH,
    DEFAULT_VEHICLE_FOLDER,
    DEFAULT_OUTPUT_FOLDER,
)
from .generator import PlacementEngine

logging.basicConfig(
    level=logging.INFO,
    format="[%(asctime)s] [%(levelname)s] %(name)s: %(message)s",
    handlers=[logging.StreamHandler(sys.stdout)],
)

logger = logging.getLogger("PlacementEngineCLI")


def main() -> None:
    parser = argparse.ArgumentParser(
        description="AI Smart Parking System - Intelligent Vehicle Placement Engine"
    )
    parser.add_argument(
        "--num-images", "-n", type=int, default=10, help="Number of synthetic images to generate"
    )
    parser.add_argument(
        "--occupancy",
        "-o",
        type=str,
        default="MEDIUM",
        choices=["VERY_LOW", "LOW", "MEDIUM", "HIGH", "NEARLY_FULL", "RANDOM"],
        help="Occupancy density mode",
    )
    parser.add_argument(
        "--custom-pct", type=float, default=None, help="Optional fixed custom occupancy percentage (0-100)"
    )
    parser.add_argument(
        "--output-dir", type=str, default=str(DEFAULT_OUTPUT_FOLDER), help="Output directory path"
    )
    parser.add_argument(
        "--vehicle-folder", type=str, default=str(DEFAULT_VEHICLE_FOLDER), help="Vehicle PNG templates folder"
    )
    parser.add_argument(
        "--map-path", type=str, default=str(DEFAULT_MAP_PATH), help="Path to reference parking_map.png"
    )
    parser.add_argument(
        "--json-path", type=str, default=str(DEFAULT_JSON_PATH), help="Path to slot_coordinates.json"
    )
    parser.add_argument(
        "--seed", type=int, default=None, help="Random seed for reproducible generation"
    )
    parser.add_argument(
        "--no-color-aug", action="store_true", help="Disable random color variation on vehicle templates"
    )

    args = parser.parse_args()

    occ_mode = OccupancyMode(args.occupancy.upper())

    cfg = PlacementConfig(
        parking_map_path=Path(args.map_path),
        slot_coordinates_path=Path(args.json_path),
        vehicle_folder=Path(args.vehicle_folder),
        output_folder=Path(args.output_dir),
        num_images=args.num_images,
        occupancy_mode=occ_mode,
        custom_occupancy_pct=args.custom_pct,
        random_seed=args.seed,
        enable_color_augmentation=not args.no_color_aug,
    )

    try:
        engine = PlacementEngine(config=cfg)
        engine.generate_batch()
    except Exception as e:
        logger.error(f"Execution failed: {e}")
        sys.exit(1)


if __name__ == "__main__":
    main()
