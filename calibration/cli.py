"""
Command Line Interface (CLI) for Parking Slot Calibration System.
"""

import argparse
import sys
import logging
from pathlib import Path

from .config import DEFAULT_MAP_PATH, DEFAULT_JSON_PATH, DEFAULT_OUTPUT_IMAGE_PATH
from .annotator import ParkingSlotAnnotator
from .storage import CalibrationStorage
from .validator import SlotValidator
from .visualizer import SlotVisualizer
from .auto_detector import SlotAutoDetector

logging.basicConfig(
    level=logging.INFO,
    format="[%(asctime)s] [%(levelname)s] %(name)s: %(message)s",
    handlers=[logging.StreamHandler(sys.stdout)],
)

logger = logging.getLogger("CalibrationCLI")


def cmd_calibrate(args: argparse.Namespace) -> None:
    """Launch interactive calibration tool."""
    try:
        json_path = Path(args.json)
        auto_resume = not args.no_resume

        if auto_resume and json_path.exists():
            storage = CalibrationStorage(json_path=json_path)
            existing_data = storage.load()
            if existing_data.slots:
                print("=========================================================")
                print(f"Existing calibration file detected at: {json_path}")
                print(f"Contains {len(existing_data.slots)} calibrated parking slots.")
                print("=========================================================")
                try:
                    ans = input("Resume previous calibration? [Y] Resume  [N] Start New Calibration (default Y): ").strip().upper()
                    if ans == "N":
                        auto_resume = False
                        logger.info("Starting fresh calibration session from Slot 1.")
                except (EOFError, KeyboardInterrupt):
                    pass

        annotator = ParkingSlotAnnotator(
            image_path=Path(args.image),
            json_path=json_path,
            auto_resume=auto_resume,
        )
        annotator.run()
    except Exception as e:
        logger.error(f"Error running calibration GUI: {e}")
        sys.exit(1)


def cmd_validate(args: argparse.Namespace) -> None:
    """Validate all slots in slot_coordinates.json."""
    storage = CalibrationStorage(json_path=Path(args.json))
    data = storage.load()
    validator = SlotValidator()

    logger.info(f"Validating {len(data.slots)} slots in {args.json}...")
    val_res = validator.validate_dataset(data.slots)

    if val_res.is_valid:
        logger.info(f"Validation finished. All {len(data.slots)} slots are valid with 0 errors.")
    else:
        logger.warning(f"Validation completed with errors:")
        for err in val_res.errors:
            logger.error(f"  - {err}")

    if val_res.warnings:
        for warn in val_res.warnings:
            logger.warning(f"  - Warning: {warn}")



def cmd_export(args: argparse.Namespace) -> None:
    """Export visual overlay image parking_map_calibrated.png."""
    storage = CalibrationStorage(json_path=Path(args.json))
    data = storage.load()

    success = SlotVisualizer.export_overlay_image(
        image_path=args.image,
        data=data,
        output_path=args.output,
    )
    if success:
        logger.info(f"Exported calibrated overlay map to {args.output}")
    else:
        logger.error(f"Failed to export overlay image.")


def cmd_stats(args: argparse.Namespace) -> None:
    """Print statistical summary of calibrated slots."""
    storage = CalibrationStorage(json_path=Path(args.json))
    data = storage.load()

    if not data.slots:
        print("No slots calibrated yet.")
        return

    print("=========================================================")
    print("PARKING SLOT CALIBRATION SUMMARY STATISTICS")
    print("=========================================================")
    print(f"Map Image: {data.metadata.image_name}")
    print(f"Image Resolution: {data.metadata.image_width} x {data.metadata.image_height}")
    print(f"Total Calibrated Slots: {len(data.slots)}")
    print(f"Last Calibrated At: {data.metadata.calibrated_at}")
    print("---------------------------------------------------------")

    verticals = sum(1 for s in data.slots if s.orientation == "VERTICAL")
    horizontals = sum(1 for s in data.slots if s.orientation == "HORIZONTAL")
    angled = sum(1 for s in data.slots if s.orientation == "ANGLED")

    print(f"Orientations: {verticals} Vertical, {horizontals} Horizontal, {angled} Angled")
    areas = [s.area for s in data.slots]
    widths = [s.width for s in data.slots]
    heights = [s.height for s in data.slots]

    print(f"Average Area: {sum(areas)/len(areas):.2f} px² (Min: {min(areas):.1f}, Max: {max(areas):.1f})")
    print(f"Average Slot Dimensions: {sum(widths)/len(widths):.1f} x {sum(heights)/len(heights):.1f} px")
    print("=========================================================")


def cmd_autodetect(args: argparse.Namespace) -> None:
    """Run semi-automated contour detector."""
    detector = SlotAutoDetector()
    slots = detector.detect_slots(Path(args.image))
    if slots:
        storage = CalibrationStorage(json_path=Path(args.json))
        data = storage.load()
        for slot in slots:
            data = storage.add_or_update_slot(slot)
        logger.info(f"Saved {len(slots)} auto-detected slots to {args.json}")
    else:
        logger.info("No candidates auto-detected.")


def main() -> None:
    parser = argparse.ArgumentParser(
        description="AI Smart Parking System - Parking Slot Calibration CLI"
    )
    subparsers = parser.add_subparsers(dest="command", help="Sub-commands")

    # Command: calibrate
    p_cal = subparsers.add_parser("calibrate", help="Launch interactive OpenCV GUI calibrator")
    p_cal.add_argument("--image", default=str(DEFAULT_MAP_PATH), help="Path to reference parking_map.png")
    p_cal.add_argument("--json", default=str(DEFAULT_JSON_PATH), help="Path to slot_coordinates.json")
    p_cal.add_argument("--no-resume", action="store_true", help="Start new calibration session without loading existing progress")
    p_cal.set_defaults(func=cmd_calibrate)

    # Command: validate
    p_val = subparsers.add_parser("validate", help="Validate existing slot_coordinates.json")
    p_val.add_argument("--json", default=str(DEFAULT_JSON_PATH), help="Path to slot_coordinates.json")
    p_val.set_defaults(func=cmd_validate)

    # Command: export
    p_exp = subparsers.add_parser("export", help="Export visual overlay image")
    p_exp.add_argument("--image", default=str(DEFAULT_MAP_PATH), help="Path to reference parking_map.png")
    p_exp.add_argument("--json", default=str(DEFAULT_JSON_PATH), help="Path to slot_coordinates.json")
    p_exp.add_argument("--output", default=str(DEFAULT_OUTPUT_IMAGE_PATH), help="Path to save parking_map_calibrated.png")
    p_exp.set_defaults(func=cmd_export)

    # Command: stats
    p_stat = subparsers.add_parser("stats", help="Display slot calibration statistics")
    p_stat.add_argument("--json", default=str(DEFAULT_JSON_PATH), help="Path to slot_coordinates.json")
    p_stat.set_defaults(func=cmd_stats)

    # Command: autodetect
    p_auto = subparsers.add_parser("autodetect", help="Run semi-automated contour detector helper")
    p_auto.add_argument("--image", default=str(DEFAULT_MAP_PATH), help="Path to reference parking_map.png")
    p_auto.add_argument("--json", default=str(DEFAULT_JSON_PATH), help="Path to slot_coordinates.json")
    p_auto.set_defaults(func=cmd_autodetect)

    args = parser.parse_args()
    if not hasattr(args, "func"):
        # Default action: launch calibrator if no subcommand specified
        parser.print_help()
    else:
        args.func(args)


if __name__ == "__main__":
    main()
