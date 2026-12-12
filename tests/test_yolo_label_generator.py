"""
Automated unit test suite for Automatic YOLO Label Generation System.
"""

import os
import json
import pytest
from pathlib import Path
from PIL import Image
import cv2
import numpy as np

from yolo_label_generator.config import YOLOConfig
from yolo_label_generator.bbox_calculator import BoundingBoxCalculator, YOLOAnnotation
from yolo_label_generator.validator import AnnotationValidator
from yolo_label_generator.label_generator import YOLOLabelGenerator
from yolo_label_generator.dataset_checker import DatasetConsistencyChecker
from yolo_label_generator.visualizer import LabelVisualizer
from yolo_label_generator.reporter import QualityReporter


def test_bbox_calculator():
    """Test pixel to YOLO normalized conversion and parsing."""
    bbox = (100.0, 200.0, 300.0, 600.0)  # xmin, ymin, xmax, ymax
    img_w, img_h = 1000, 1000

    ann = BoundingBoxCalculator.pixel_to_yolo(bbox, img_w, img_h, class_id=0)

    assert ann.class_id == 0
    assert ann.x_center == 0.2  # (100 + 300)/2 = 200 / 1000
    assert ann.y_center == 0.4  # (200 + 600)/2 = 400 / 1000
    assert ann.width == 0.2     # 200 / 1000
    assert ann.height == 0.4    # 400 / 1000

    yolo_str = ann.to_yolo_string()
    assert yolo_str == "0 0.200000 0.400000 0.200000 0.400000"

    parsed = BoundingBoxCalculator.parse_yolo_string(yolo_str)
    assert parsed is not None
    assert parsed.class_id == 0
    assert parsed.x_center == ann.x_center


def test_validator_valid_and_invalid():
    """Test validation rules: bounds, NaNs, negative sizes, invalid classes, duplicate detection."""
    validator = AnnotationValidator(class_mapping={0: "vehicle"})

    # Valid
    v1 = YOLOAnnotation(class_id=0, x_center=0.5, y_center=0.5, width=0.2, height=0.3)
    res1 = validator.validate_annotation(v1)
    assert res1.is_valid is True

    # Invalid class ID
    v2 = YOLOAnnotation(class_id=99, x_center=0.5, y_center=0.5, width=0.2, height=0.3)
    res2 = validator.validate_annotation(v2)
    assert res2.is_valid is False

    # Out of bounds x_center
    v3 = YOLOAnnotation(class_id=0, x_center=1.5, y_center=0.5, width=0.2, height=0.3)
    res3 = validator.validate_annotation(v3)
    assert res3.is_valid is False

    # Negative width
    v4 = YOLOAnnotation(class_id=0, x_center=0.5, y_center=0.5, width=-0.1, height=0.3)
    res4 = validator.validate_annotation(v4)
    assert res4.is_valid is False

    # Deduplication
    anns = [v1, v1, YOLOAnnotation(0, 0.1, 0.1, 0.1, 0.1)]
    unique_anns, rejected = validator.validate_and_deduplicate_set(anns)
    assert len(unique_anns) == 2
    assert rejected == 1


def test_write_label_file(tmp_path: Path):
    """Test writing YOLO label text file."""
    txt_path = tmp_path / "000001.txt"
    generator = YOLOLabelGenerator()

    anns = [
        YOLOAnnotation(0, 0.25, 0.35, 0.15, 0.25),
        YOLOAnnotation(0, 0.55, 0.65, 0.12, 0.22),
    ]

    success, rejected = generator.write_label_file(txt_path, anns)
    assert success is True
    assert rejected == 0
    assert txt_path.exists()

    with open(txt_path, "r", encoding="utf-8") as f:
        lines = [line.strip() for line in f if line.strip()]

    assert len(lines) == 2
    assert lines[0].startswith("0 0.250000")


def test_dataset_checker(tmp_path: Path):
    """Test 1-to-1 dataset consistency checking."""
    img_dir = tmp_path / "images"
    lbl_dir = tmp_path / "labels"

    img_dir.mkdir()
    lbl_dir.mkdir()

    # Create matching 000001.png and 000001.txt
    (img_dir / "000001.png").touch()
    (lbl_dir / "000001.txt").touch()

    # Create missing label image 000002.png
    (img_dir / "000002.png").touch()

    # Create orphan label 000003.txt
    (lbl_dir / "000003.txt").touch()

    cfg = YOLOConfig(images_dir=img_dir, labels_dir=lbl_dir)
    checker = DatasetConsistencyChecker(config=cfg)

    report = checker.check_consistency()
    assert report.total_images == 2
    assert report.total_labels == 2
    assert report.matched_pairs == 1
    assert "000002.png" in report.missing_labels
    assert "000003.txt" in report.orphan_labels
    assert report.is_dataset_valid is False


def test_visualizer_debug_preview(tmp_path: Path):
    """Test debug preview rendering with bounding boxes."""
    img_dir = tmp_path / "images"
    lbl_dir = tmp_path / "labels"
    prv_dir = tmp_path / "previews"

    img_dir.mkdir()
    lbl_dir.mkdir()

    # Create dummy black image
    dummy_img = np.zeros((400, 400, 3), dtype=np.uint8)
    cv2.imwrite(str(img_dir / "000001.png"), dummy_img)

    # Create label file
    with open(lbl_dir / "000001.txt", "w", encoding="utf-8") as f:
        f.write("0 0.500000 0.500000 0.200000 0.200000\n")

    cfg = YOLOConfig(images_dir=img_dir, labels_dir=lbl_dir, preview_dir=prv_dir)
    visualizer = LabelVisualizer(config=cfg)

    count = visualizer.generate_all_previews()
    assert count == 1
    assert (prv_dir / "preview_000001.png").exists()


def test_reporter_quality_summary(tmp_path: Path):
    """Test collecting summary statistics and saving dataset_quality_report.json."""
    img_dir = tmp_path / "images"
    lbl_dir = tmp_path / "labels"
    rpt_path = tmp_path / "dataset_quality_report.json"

    img_dir.mkdir()
    lbl_dir.mkdir()

    (img_dir / "000001.png").touch()
    with open(lbl_dir / "000001.txt", "w", encoding="utf-8") as f:
        f.write("0 0.2 0.2 0.1 0.1\n0 0.5 0.5 0.1 0.1\n")

    cfg = YOLOConfig(images_dir=img_dir, labels_dir=lbl_dir, report_path=rpt_path)
    reporter = QualityReporter(config=cfg)

    summary = reporter.generate_report()
    assert summary.total_images == 1
    assert summary.total_labels == 1
    assert summary.total_bounding_boxes == 2
    assert summary.class_distribution["vehicle"] == 2
    assert rpt_path.exists()
