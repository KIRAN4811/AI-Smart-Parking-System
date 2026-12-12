"""
Automated unit test suite for Parking Slot Calibration System.
"""

import os
import json
import numpy as np
import pytest
from pathlib import Path

from calibration.geometry import (
    order_points_clockwise,
    calculate_center,
    calculate_min_area_rect,
    calculate_polygon_area,
    calculate_bounding_box,
    classify_orientation,
    compute_slot_metadata,
)
from calibration.validator import SlotValidator
from calibration.schema import ParkingSlot, SlotCoordinatesData, MapMetadata
from calibration.storage import CalibrationStorage
from calibration.visualizer import SlotVisualizer


def test_order_points_clockwise():
    """Verify points are correctly ordered Top-Left, Top-Right, Bottom-Right, Bottom-Left."""
    unordered = [[150, 200], [100, 100], [150, 100], [100, 200]]
    ordered = order_points_clockwise(unordered)

    assert ordered[0] == [100, 100]  # Top-Left
    assert ordered[1] == [150, 100]  # Top-Right
    assert ordered[2] == [150, 200]  # Bottom-Right
    assert ordered[3] == [100, 200]  # Bottom-Left


def test_geometry_calculations():
    """Test geometric area, centroid, bounding box, minAreaRect calculations."""
    pts = [[100, 100], [200, 100], [200, 300], [100, 300]]
    
    center = calculate_center(pts)
    assert center == [150.0, 200.0]

    area = calculate_polygon_area(pts)
    assert pytest.approx(area, 0.1) == 20000.0

    bbox = calculate_bounding_box(pts)
    assert bbox == [100, 100, 100, 200]

    width, height, angle = calculate_min_area_rect(pts)
    assert pytest.approx(width, 0.1) == 200.0
    assert pytest.approx(height, 0.1) == 100.0


def test_orientation_classification():
    """Test classification of vertical, horizontal, angled slots."""
    vert_pts = [[100, 100], [150, 100], [150, 300], [100, 300]]
    vert_slot = compute_slot_metadata(slot_id=1, points=vert_pts)
    assert vert_slot.orientation == "VERTICAL"

    horiz_pts = [[100, 100], [300, 100], [300, 150], [100, 150]]
    horiz_slot = compute_slot_metadata(slot_id=2, points=horiz_pts)
    assert horiz_slot.orientation == "HORIZONTAL"

    angled_pts = [[100, 100], [170, 130], [130, 200], [60, 170]]
    angled_slot = compute_slot_metadata(slot_id=3, points=angled_pts)
    assert angled_slot.orientation == "ANGLED"


def test_validator_valid_slot():
    """Verify validator accepts valid rectangular slots."""
    validator = SlotValidator()
    pts = [[100, 100], [150, 100], [150, 250], [100, 250]]
    res = validator.validate(pts)

    assert res.is_valid is True
    assert len(res.errors) == 0


def test_validator_invalid_slots():
    """Verify validator rejects non-convex, duplicate, or tiny slots."""
    validator = SlotValidator()

    # 1. Non-convex / self-intersecting polygon (bowtie shape)
    bowtie = [[100, 100], [200, 200], [200, 100], [100, 200]]
    res1 = validator.validate(bowtie)
    assert res1.is_valid is False
    assert any("non-convex" in err for err in res1.errors)

    # 2. Duplicate points
    dup_pts = [[100, 100], [100, 100], [200, 200], [100, 200]]
    res2 = validator.validate(dup_pts)
    assert res2.is_valid is False
    assert any("too close" in err for err in res2.errors)

    # 3. Tiny area
    tiny_pts = [[100, 100], [105, 100], [105, 105], [100, 105]]
    res3 = validator.validate(tiny_pts)
    assert res3.is_valid is False
    assert any("area too small" in err for err in res3.errors)


def test_storage_save_and_load(tmp_path: Path):
    """Test saving and loading slot coordinates to/from JSON."""
    json_file = tmp_path / "test_slots.json"
    storage = CalibrationStorage(json_path=json_file)

    pts = [[100, 100], [150, 100], [150, 250], [100, 250]]
    slot1 = compute_slot_metadata(slot_id=1, points=pts)

    data = SlotCoordinatesData(slots=[slot1])
    assert storage.save(data) is True

    # Reload from file
    loaded_data = storage.load()
    assert len(loaded_data.slots) == 1
    loaded_slot = loaded_data.slots[0]
    assert loaded_slot.slot_id == 1
    assert loaded_slot.points == slot1.points
    assert loaded_slot.center == slot1.center
    assert loaded_slot.area == slot1.area
    assert loaded_slot.orientation == slot1.orientation


def test_storage_resume_and_backup(tmp_path: Path):
    """Test adding/updating slots and automatic backup creation."""
    json_file = tmp_path / "resume_slots.json"
    storage = CalibrationStorage(json_path=json_file)

    slot1 = compute_slot_metadata(slot_id=1, points=[[10, 10], [50, 10], [50, 100], [10, 100]])
    storage.add_or_update_slot(slot1)

    slot2 = compute_slot_metadata(slot_id=2, points=[[60, 10], [100, 10], [100, 100], [60, 100]])
    storage.add_or_update_slot(slot2)

    data = storage.load()
    assert len(data.slots) == 2
    assert [s.slot_id for s in data.slots] == [1, 2]

    # Verify backup file exists
    assert storage.backup_path.exists()


def test_visualizer_export(tmp_path: Path):
    """Test generating calibrated overlay image."""
    map_img_path = tmp_path / "dummy_map.png"
    out_img_path = tmp_path / "calibrated_out.png"

    # Create dummy black map image
    dummy_img = np.zeros((500, 500, 3), dtype=np.uint8)
    import cv2
    cv2.imwrite(str(map_img_path), dummy_img)

    slot1 = compute_slot_metadata(slot_id=1, points=[[50, 50], [150, 50], [150, 200], [50, 200]])
    data = SlotCoordinatesData(slots=[slot1])

    success = SlotVisualizer.export_overlay_image(
        image_path=str(map_img_path),
        data=data,
        output_path=str(out_img_path),
    )
    assert success is True
    assert out_img_path.exists()


def test_db_synchronization():
    """Test automatic database synchronization from calibration slot data."""
    from calibration.db_sync import sync_calibration_to_db
    pts = [[100, 100], [150, 100], [150, 250], [100, 250]]
    slot1 = compute_slot_metadata(slot_id=1, points=pts)
    data = SlotCoordinatesData(slots=[slot1])

    success = sync_calibration_to_db(data)
    assert success is True

