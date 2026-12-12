import pytest
import os
import json
from unittest.mock import patch
from backend.app.services.parking_map_service import ParkingMapManager
from backend.app.schemas.parking_map import ParkingMapSchema, ParkingSlotSchema, SlotStatusEnum
from backend.app.config import settings


def test_load_calibration_data():
    """
    Test that ParkingMapManager loads slot_coordinates.json as primary source of truth.
    """
    manager = ParkingMapManager.get_instance()
    parking_map = manager.load_config()

    assert isinstance(parking_map, ParkingMapSchema)
    assert parking_map.total_slots == 42
    assert len(parking_map.slots) == 42
    assert parking_map.image_width == 1254
    assert parking_map.image_height == 1254

    # Verify first slot structure and conversion from calibration
    slot1 = parking_map.slots[0]
    assert isinstance(slot1, ParkingSlotSchema)
    assert slot1.slot_id == "01"
    assert slot1.slot_name == "Slot-01"
    assert slot1.x_coordinate == 181
    assert slot1.y_coordinate == 136
    assert slot1.width == 66
    assert slot1.height == 145
    assert slot1.status == SlotStatusEnum.AVAILABLE


def test_fallback_to_config_when_calibration_missing(tmp_path):
    """
    Test backward compatibility fallback to parking_map_config.json when slot_coordinates.json is missing.
    """
    manager = ParkingMapManager.get_instance()
    fake_calib_path = str(tmp_path / "non_existent_slot_coordinates.json")

    with patch.object(settings, "SLOT_COORDINATES_PATH", fake_calib_path):
        parking_map = manager.load_config()

        # Should fall back to parking_map_config.json
        assert parking_map.map_id == "MAP_ZONE_A_42"
        assert parking_map.total_slots in (42, 50)
        assert len(parking_map.slots) in (42, 50)
        assert parking_map.image_width == 1600

    # Reload calibration data for remaining tests
    manager.load_config()


def test_get_slot_by_id():
    """
    Test retrieving a single slot by ID.
    """
    manager = ParkingMapManager.get_instance()
    manager.load_config()

    slot = manager.get_slot_by_id("01")
    assert slot is not None
    assert slot.slot_id == "01"

    non_existent = manager.get_slot_by_id("9999")
    assert non_existent is None


def test_update_slot_statuses():
    """
    Test updating slot status values in memory.
    """
    manager = ParkingMapManager.get_instance()
    manager.load_config()

    updated = manager.update_slot_statuses({"01": SlotStatusEnum.OCCUPIED, "02": SlotStatusEnum.RESERVED})
    assert updated.slots[0].status == SlotStatusEnum.OCCUPIED
    assert updated.slots[1].status == SlotStatusEnum.RESERVED


def test_synchronize_prediction_results():
    """
    Test prediction results synchronization with calibrated slots.
    """
    manager = ParkingMapManager.get_instance()
    manager.load_config()

    sync_map = manager.synchronize_prediction_results(
        available_count=40,
        occupied_count=2,
        detected_boxes=[
            {"cx": 17.0, "cy": 16.0, "is_occupied": True}, # near Slot 01 (~17% x, 16% y)
        ]
    )

    assert isinstance(sync_map, ParkingMapSchema)
    assert len(sync_map.slots) == 42
    # Coordinates must remain fixed
    assert sync_map.slots[0].x_coordinate == 181
    assert sync_map.slots[0].y_coordinate == 136
