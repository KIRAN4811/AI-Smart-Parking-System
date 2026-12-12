"""
Automated unit test suite for Synthetic Dataset Management System.
"""

import os
import json
import pytest
from pathlib import Path
from PIL import Image
import numpy as np
import cv2

from dataset_management.config import DatasetConfig
from dataset_management.validator import DatasetValidator, ValidatedPair
from dataset_management.splitter import DatasetSplitter
from dataset_management.manager import DatasetManager
from dataset_management.yaml_generator import YAMLGenerator
from dataset_management.analyzer import DatasetAnalyzer
from dataset_management.visualizer import DatasetVisualizer


@pytest.fixture
def sample_raw_dataset(tmp_path: Path):
    """Create sample images and matching YOLO label files for testing."""
    img_dir = tmp_path / "raw_images"
    lbl_dir = tmp_path / "raw_labels"
    img_dir.mkdir()
    lbl_dir.mkdir()

    pairs: list[tuple[Path, Path]] = []
    for i in range(1, 11):
        stem = f"{i:06d}"
        img_p = img_dir / f"{stem}.png"
        lbl_p = lbl_dir / f"{stem}.txt"

        # Dummy image
        dummy_arr = np.zeros((200, 200, 3), dtype=np.uint8)
        cv2.imwrite(str(img_p), dummy_arr)

        # Dummy YOLO label
        with open(lbl_p, "w", encoding="utf-8") as f:
            f.write("0 0.5 0.5 0.2 0.2\n")

        pairs.append((img_p, lbl_p))

    return img_dir, lbl_dir


def test_dataset_validator(sample_raw_dataset):
    """Test validation of raw image and label pairs."""
    img_dir, lbl_dir = sample_raw_dataset
    cfg = DatasetConfig(source_images_dir=img_dir, source_labels_dir=lbl_dir)
    validator = DatasetValidator(config=cfg)

    valid_pairs, rejected = validator.validate_dataset()
    assert len(valid_pairs) == 10
    assert len(rejected) == 0


def test_dataset_splitter(sample_raw_dataset):
    """Test deterministic train/val/test ratio splitting (70/20/10)."""
    img_dir, lbl_dir = sample_raw_dataset
    cfg = DatasetConfig(source_images_dir=img_dir, source_labels_dir=lbl_dir)
    validator = DatasetValidator(config=cfg)
    valid_pairs, _ = validator.validate_dataset()

    splitter = DatasetSplitter(config=cfg)

    split1 = splitter.split_dataset(valid_pairs, random_seed=42)
    split2 = splitter.split_dataset(valid_pairs, random_seed=42)

    assert len(split1.train_pairs) == 7
    assert len(split1.valid_pairs) == 2
    assert len(split1.test_pairs) == 1

    # Verify seed reproducibility
    stems1 = [p.stem for p in split1.train_pairs]
    stems2 = [p.stem for p in split2.train_pairs]
    assert stems1 == stems2


def test_dataset_manager(sample_raw_dataset, tmp_path: Path):
    """Test directory structure population."""
    img_dir, lbl_dir = sample_raw_dataset
    tgt_dir = tmp_path / "YOLO_Dataset"

    cfg = DatasetConfig(source_images_dir=img_dir, source_labels_dir=lbl_dir, target_dataset_dir=tgt_dir)
    validator = DatasetValidator(config=cfg)
    valid_pairs, _ = validator.validate_dataset()

    splitter = DatasetSplitter(config=cfg)
    split_res = splitter.split_dataset(valid_pairs)

    manager = DatasetManager(config=cfg)
    assert manager.populate_dataset(split_res) is True

    assert (tgt_dir / "train" / "images").exists()
    assert (tgt_dir / "train" / "labels").exists()
    assert (tgt_dir / "valid" / "images").exists()
    assert (tgt_dir / "test" / "images").exists()

    train_imgs = list((tgt_dir / "train" / "images").glob("*.png"))
    assert len(train_imgs) == 7


def test_yaml_generator(tmp_path: Path):
    """Test generating official data.yaml file."""
    tgt_dir = tmp_path / "YOLO_Dataset"
    cfg = DatasetConfig(target_dataset_dir=tgt_dir)

    yaml_gen = YAMLGenerator(config=cfg)
    yaml_path = yaml_gen.generate_data_yaml()

    assert yaml_path.exists()
    content = yaml_path.read_text(encoding="utf-8")

    assert "train: train/images" in content
    assert "val: valid/images" in content
    assert "test: test/images" in content
    assert "0: vehicle" in content


def test_dataset_analyzer_and_visualizer(sample_raw_dataset, tmp_path: Path):
    """Test statistical analysis and visualization previews/charts."""
    img_dir, lbl_dir = sample_raw_dataset
    tgt_dir = tmp_path / "YOLO_Dataset"
    prv_dir = tmp_path / "dataset_preview"

    cfg = DatasetConfig(
        source_images_dir=img_dir,
        source_labels_dir=lbl_dir,
        target_dataset_dir=tgt_dir,
        preview_dir=prv_dir,
    )

    # Populate dataset first
    validator = DatasetValidator(config=cfg)
    valid_pairs, _ = validator.validate_dataset()
    splitter = DatasetSplitter(config=cfg)
    split_res = splitter.split_dataset(valid_pairs)
    manager = DatasetManager(config=cfg)
    manager.populate_dataset(split_res)

    analyzer = DatasetAnalyzer(config=cfg)
    summary = analyzer.analyze_dataset()

    assert summary.total_images == 10
    assert summary.train_images == 7
    assert summary.valid_images == 2
    assert summary.test_images == 1
    assert summary.total_bounding_boxes == 10
    assert (tgt_dir / "dataset_summary.json").exists()

    visualizer = DatasetVisualizer(config=cfg)
    previews = visualizer.generate_previews_and_charts(summary)

    assert len(previews) >= 2
    assert (prv_dir / "class_distribution.png").exists()
    assert (prv_dir / "occupancy_distribution.png").exists()
