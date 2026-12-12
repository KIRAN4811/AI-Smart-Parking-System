"""
Command Line Interface (CLI) for Synthetic Dataset Management System.
"""

import argparse
import sys
import logging
from pathlib import Path

from .config import (
    DatasetConfig,
    DEFAULT_SOURCE_IMAGES_DIR,
    DEFAULT_SOURCE_LABELS_DIR,
    DEFAULT_TARGET_DATASET_DIR,
    DEFAULT_PREVIEW_DIR,
)
from .validator import DatasetValidator
from .splitter import DatasetSplitter
from .manager import DatasetManager
from .yaml_generator import YAMLGenerator
from .analyzer import DatasetAnalyzer
from .visualizer import DatasetVisualizer

logging.basicConfig(
    level=logging.INFO,
    format="[%(asctime)s] [%(levelname)s] %(name)s: %(message)s",
    handlers=[logging.StreamHandler(sys.stdout)],
)

logger = logging.getLogger("DatasetManagerCLI")


def cmd_prepare(args: argparse.Namespace) -> None:
    """Run full dataset preparation pipeline."""
    cfg = DatasetConfig(
        source_images_dir=Path(args.source_images),
        source_labels_dir=Path(args.source_labels),
        target_dataset_dir=Path(args.target_dataset),
        preview_dir=Path(args.preview_dir),
        train_ratio=args.train_ratio,
        valid_ratio=args.val_ratio,
        test_ratio=args.test_ratio,
        random_seed=args.seed,
    )

    validator = DatasetValidator(config=cfg)
    valid_pairs, rejected = validator.validate_dataset()

    if not valid_pairs:
        logger.error("No valid image/label pairs found to prepare dataset.")
        sys.exit(1)

    splitter = DatasetSplitter(config=cfg)
    split_res = splitter.split_dataset(valid_pairs)

    manager = DatasetManager(config=cfg)
    manager.populate_dataset(split_res)

    yaml_gen = YAMLGenerator(config=cfg)
    yaml_path = yaml_gen.generate_data_yaml()

    analyzer = DatasetAnalyzer(config=cfg)
    summary = analyzer.analyze_dataset(rejected_count=len(rejected))

    visualizer = DatasetVisualizer(config=cfg)
    visualizer.generate_previews_and_charts(summary)

    print("=========================================================")
    print("[OK] PRODUCTION DATASET PREPARATION COMPLETE!")
    print("=========================================================")
    print(f"Target Directory: {cfg.target_dataset_dir}")
    print(f"Official data.yaml: {yaml_path}")
    print(f"Train / Valid / Test Images: {summary.train_images} / {summary.valid_images} / {summary.test_images}")
    print(f"Total Annotations: {summary.total_bounding_boxes}")
    print(f"Dataset Size: {summary.dataset_size_mb} MB")
    print("=========================================================")


def main() -> None:
    parser = argparse.ArgumentParser(
        description="AI Smart Parking System - Synthetic Dataset Management CLI"
    )
    subparsers = parser.add_subparsers(dest="command", help="Sub-commands")

    # Command: prepare
    p_prep = subparsers.add_parser("prepare", help="Run complete dataset preparation pipeline")
    p_prep.add_argument("--source-images", default=str(DEFAULT_SOURCE_IMAGES_DIR), help="Path to source placed images")
    p_prep.add_argument("--source-labels", default=str(DEFAULT_SOURCE_LABELS_DIR), help="Path to source yolo labels")
    p_prep.add_argument("--target-dataset", default=str(DEFAULT_TARGET_DATASET_DIR), help="Path to output YOLO dataset")
    p_prep.add_argument("--preview-dir", default=str(DEFAULT_PREVIEW_DIR), help="Path to dataset_preview directory")
    p_prep.add_argument("--train-ratio", type=float, default=0.70, help="Train ratio (0.70)")
    p_prep.add_argument("--val-ratio", type=float, default=0.20, help="Validation ratio (0.20)")
    p_prep.add_argument("--test-ratio", type=float, default=0.10, help="Test ratio (0.10)")
    p_prep.add_argument("--seed", type=int, default=42, help="Random seed for reproducible split")
    p_prep.set_defaults(func=cmd_prepare)

    args = parser.parse_args()
    if not hasattr(args, "func"):
        # Default action: run prepare if no subcommand specified
        sys.argv.append("prepare")
        args = parser.parse_args()
        args.func(args)
    else:
        args.func(args)


if __name__ == "__main__":
    main()
