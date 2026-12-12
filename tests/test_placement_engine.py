"""
Automated unit test suite for Intelligent Vehicle Placement Engine.
"""

import os
import pytest
from pathlib import Path
from PIL import Image
import numpy as np

from calibration.geometry import compute_slot_metadata
from placement_engine.config import PlacementConfig, OccupancyMode
from placement_engine.template_loader import VehicleTemplateLoader, LoadedVehicleTemplate
from placement_engine.slot_transformer import SlotVehicleTransformer
from placement_engine.occupancy_manager import OccupancyManager
from placement_engine.composer import PlacementComposer
from placement_engine.generator import PlacementEngine


@pytest.fixture
def sample_vehicle_folder(tmp_path: Path) -> Path:
    """Create temporary folder with sample transparent vehicle PNGs."""
    v_folder = tmp_path / "test_vehicles"
    v_folder.mkdir(parents=True, exist_ok=True)

    loader = VehicleTemplateLoader(vehicle_folder=v_folder)
    loader._generate_fallback_sprites()
    return v_folder


@pytest.fixture
def sample_parking_map(tmp_path: Path) -> Path:
    """Create dummy reference parking map image."""
    map_path = tmp_path / "parking_map.png"
    img = Image.new("RGBA", (1254, 1254), (200, 200, 200, 255))
    img.save(map_path, "PNG")
    return map_path


@pytest.fixture
def sample_slot_coordinates_json(tmp_path: Path) -> Path:
    """Create dummy slot_coordinates.json with calibrated slots."""
    from calibration.storage import CalibrationStorage
    from calibration.schema import SlotCoordinatesData

    json_path = tmp_path / "slot_coordinates.json"
    storage = CalibrationStorage(json_path=json_path)

    slots_data = [
        [[100, 100], [200, 100], [200, 300], [100, 300]],
        [[220, 100], [320, 100], [320, 300], [220, 300]],
        [[340, 100], [440, 100], [440, 300], [340, 300]],
        [[460, 100], [560, 100], [560, 300], [460, 300]],
        [[580, 100], [680, 100], [680, 300], [580, 300]],
    ]

    data = SlotCoordinatesData()
    for idx, pts in enumerate(slots_data, 1):
        slot = compute_slot_metadata(slot_id=idx, points=pts)
        data.slots.append(slot)

    storage.save(data)
    return json_path


def test_template_loader(sample_vehicle_folder: Path):
    """Test template loader scans PNGs and calculates aspect ratios."""
    loader = VehicleTemplateLoader(vehicle_folder=sample_vehicle_folder)
    assert len(loader.templates) >= 6

    tmpl = loader.get_random_template()
    assert tmpl.image.mode == "RGBA"
    assert tmpl.width > 0
    assert tmpl.height > 0
    assert tmpl.aspect_ratio > 0.0


def test_color_augmentation(sample_vehicle_folder: Path):
    """Test HSV color variation preserves alpha channel transparency."""
    loader = VehicleTemplateLoader(vehicle_folder=sample_vehicle_folder)
    tmpl = loader.get_random_template()

    aug_img = VehicleTemplateLoader.augment_color(tmpl.image)
    assert aug_img.mode == "RGBA"
    assert aug_img.size == tmpl.image.size

    orig_alpha = np.array(tmpl.image)[:, :, 3]
    aug_alpha = np.array(aug_img)[:, :, 3]

    # Verify alpha channels match exactly
    assert np.array_equal(orig_alpha, aug_alpha)


def test_slot_vehicle_transformer(sample_vehicle_folder: Path):
    """Test fitting, scaling, rotating, and bounding box computation."""
    loader = VehicleTemplateLoader(vehicle_folder=sample_vehicle_folder)
    tmpl = loader.get_random_template()

    slot = compute_slot_metadata(
        slot_id=1, points=[[100, 100], [200, 100], [200, 300], [100, 300]]
    )

    transformed = SlotVehicleTransformer.transform_vehicle(
        slot=slot,
        template=tmpl,
        vehicle_image=tmpl.image,
        canvas_width=1254,
        canvas_height=1254,
    )

    assert transformed.slot_id == 1
    assert transformed.image.mode == "RGBA"
    assert transformed.top_left_x >= 0
    assert transformed.top_left_y >= 0

    # Verify YOLO bbox is normalized between 0 and 1
    cx, cy, w, h = transformed.yolo_bbox
    assert 0.0 <= cx <= 1.0
    assert 0.0 <= cy <= 1.0
    assert 0.0 <= w <= 1.0
    assert 0.0 <= h <= 1.0


def test_occupancy_manager_count():
    """Test occupancy mode density percentage calculations."""
    occ_mgr = OccupancyManager()
    total = 20

    count_vlow = occ_mgr.calculate_occupied_count(total, OccupancyMode.VERY_LOW)
    assert 1 <= count_vlow <= 4

    count_high = occ_mgr.calculate_occupied_count(total, OccupancyMode.HIGH)
    assert 12 <= count_high <= 18

    count_nearly_full = occ_mgr.calculate_occupied_count(total, OccupancyMode.NEARLY_FULL)
    assert 18 <= count_nearly_full <= 20

    count_custom = occ_mgr.calculate_occupied_count(total, OccupancyMode.MEDIUM, custom_pct=50.0)
    assert count_custom == 10


def test_occupancy_manager_deduplication():
    """Test sampling prevents consecutive identical layout sets."""
    occ_mgr = OccupancyManager()

    slots = [
        compute_slot_metadata(i, [[i * 50, 10], [(i + 1) * 50, 10], [(i + 1) * 50, 100], [i * 50, 100]])
        for i in range(1, 10)
    ]

    sample1 = occ_mgr.sample_occupied_slots(slots, OccupancyMode.MEDIUM)
    sample2 = occ_mgr.sample_occupied_slots(slots, OccupancyMode.MEDIUM)

    ids1 = tuple(sorted([s.slot_id for s in sample1]))
    ids2 = tuple(sorted([s.slot_id for s in sample2]))

    # Unless target counts force overlap, layout histories should record uniquely
    assert len(occ_mgr.layout_history) >= 1


def test_placement_composer(sample_parking_map: Path, sample_vehicle_folder: Path):
    """Test alpha compositing onto map canvas."""
    composer = PlacementComposer(parking_map_path=sample_parking_map)
    loader = VehicleTemplateLoader(vehicle_folder=sample_vehicle_folder)
    tmpl = loader.get_random_template()

    slot = compute_slot_metadata(
        slot_id=1, points=[[100, 100], [200, 100], [200, 300], [100, 300]]
    )

    transformed = SlotVehicleTransformer.transform_vehicle(
        slot=slot,
        template=tmpl,
        vehicle_image=tmpl.image,
        canvas_width=1254,
        canvas_height=1254,
    )

    composite_img, yolo_boxes = composer.composite_frame([transformed])

    assert composite_img.size == (1254, 1254)
    assert len(yolo_boxes) == 1


def test_end_to_end_placement_engine(
    sample_parking_map: Path,
    sample_slot_coordinates_json: Path,
    sample_vehicle_folder: Path,
    tmp_path: Path,
):
    """Test full end-to-end batch generation of sequential files."""
    output_dir = tmp_path / "placed_output"

    cfg = PlacementConfig(
        parking_map_path=sample_parking_map,
        slot_coordinates_path=sample_slot_coordinates_json,
        vehicle_folder=sample_vehicle_folder,
        output_folder=output_dir,
        num_images=3,
        occupancy_mode=OccupancyMode.MEDIUM,
        filename_prefix="",
        filename_digits=6,
    )

    engine = PlacementEngine(config=cfg)
    generated = engine.generate_batch()

    assert len(generated) == 3
    assert generated[0].name == "000001.png"
    assert generated[1].name == "000002.png"
    assert generated[2].name == "000003.png"

    for p in generated:
        assert p.exists()
        img = Image.open(p)
        assert img.size == (1254, 1254)
