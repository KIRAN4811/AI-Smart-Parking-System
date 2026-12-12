"""
Command Line Interface (CLI) for Automatic YOLO Label Generation System.
"""

import argparse
import sys
import logging
from pathlib import Path

from .config import (
    YOLOConfig,
    DEFAULT_IMAGES_DIR,
    DEFAULT_LABELS_DIR,
    DEFAULT_PREVIEW_DIR,
    DEFAULT_REPORT_PATH,
)
from .label_generator import YOLOLabelGenerator
from .dataset_checker import DatasetConsistencyChecker
from .visualizer import LabelVisualizer
from .reporter import QualityReporter

logging.basicConfig(
    level=logging.INFO,
    format="[%(asctime)s] [%(levelname)s] %(name)s: %(message)s",
    handlers=[logging.StreamHandler(sys.stdout)],
)

logger = logging.getLogger("YOLOLabelGeneratorCLI")


def cmd_check(args: argparse.Namespace) -> None:
    """Run dataset consistency check."""
    cfg = YOLOConfig(images_dir=Path(args.images_dir), labels_dir=Path(args.labels_dir))
    checker = DatasetConsistencyChecker(config=cfg)
    report = checker.check_consistency()
    if report.is_dataset_valid:
        print("[OK] Dataset Consistency Check PASSED (1-to-1 image-label match).")
    else:
        print("[FAIL] Dataset Consistency Check FAILED.")
        if report.missing_labels:
            print(f"Missing Labels ({len(report.missing_labels)}): {report.missing_labels[:5]}")
        if report.orphan_labels:
            print(f"Orphan Labels ({len(report.orphan_labels)}): {report.orphan_labels[:5]}")
        sys.exit(1)


def cmd_visualize(args: argparse.Namespace) -> None:
    """Generate debug preview images with drawn bounding boxes."""
    cfg = YOLOConfig(
        images_dir=Path(args.images_dir),
        labels_dir=Path(args.labels_dir),
        preview_dir=Path(args.preview_dir),
    )
    visualizer = LabelVisualizer(config=cfg)
    count = visualizer.generate_all_previews()
    print(f"Generated {count} debug preview images in '{args.preview_dir}'.")


def cmd_report(args: argparse.Namespace) -> None:
    """Generate dataset quality report."""
    cfg = YOLOConfig(
        images_dir=Path(args.images_dir),
        labels_dir=Path(args.labels_dir),
        report_path=Path(args.report_path),
    )
    reporter = QualityReporter(config=cfg)
    summary = reporter.generate_report()
    reporter.print_summary(summary)


def main() -> None:
    parser = argparse.ArgumentParser(
        description="AI Smart Parking System - Automatic YOLO Label Generation CLI"
    )
    subparsers = parser.add_subparsers(dest="command", help="Sub-commands")

    # Check command
    p_chk = subparsers.add_parser("check", help="Run 1-to-1 dataset consistency check")
    p_chk.add_argument("--images-dir", default=str(DEFAULT_IMAGES_DIR), help="Path to images directory")
    p_chk.add_argument("--labels-dir", default=str(DEFAULT_LABELS_DIR), help="Path to labels directory")
    p_chk.set_defaults(func=cmd_check)

    # Visualize command
    p_vis = subparsers.add_parser("visualize", help="Generate debug preview images with drawn bboxes")
    p_vis.add_argument("--images-dir", default=str(DEFAULT_IMAGES_DIR), help="Path to images directory")
    p_vis.add_argument("--labels-dir", default=str(DEFAULT_LABELS_DIR), help="Path to labels directory")
    p_vis.add_argument("--preview-dir", default=str(DEFAULT_PREVIEW_DIR), help="Path to preview output directory")
    p_vis.set_defaults(func=cmd_visualize)

    # Report command
    p_rep = subparsers.add_parser("report", help="Generate dataset summary report JSON")
    p_rep.add_argument("--images-dir", default=str(DEFAULT_IMAGES_DIR), help="Path to images directory")
    p_rep.add_argument("--labels-dir", default=str(DEFAULT_LABELS_DIR), help="Path to labels directory")
    p_rep.add_argument("--report-path", default=str(DEFAULT_REPORT_PATH), help="Path to save report JSON")
    p_rep.set_defaults(func=cmd_report)

    args = parser.parse_args()
    if not hasattr(args, "func"):
        parser.print_help()
    else:
        args.func(args)


if __name__ == "__main__":
    main()
