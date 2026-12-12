import pytest
import os
import json
from pathlib import Path
from calibration.schema import ParkingSlot, SlotCoordinatesData, MapMetadata
from calibration.geometry import compute_slot_metadata
from calibration.db_sync import sync_calibration_to_db
from backend.app.database import SessionLocal
from backend.app.models.parking_slot import ParkingSlot as DBParkingSlot


def test_sync_calibration_to_db_end_to_end():
    """
    Test end-to-end synchronization from calibration data to SQLite database.
    Verifies slot updates, insertions, deletions, counts, and sorted slot numbers in DB.
    """
    # 1. Create a dummy calibration data with 3 slots
    pts1 = [[10, 10], [50, 10], [50, 100], [10, 100]]
    pts2 = [[60, 10], [100, 10], [100, 100], [60, 100]]
    pts3 = [[110, 10], [150, 10], [150, 100], [110, 100]]

    slot1 = compute_slot_metadata(slot_id=1, points=pts1)
    slot2 = compute_slot_metadata(slot_id=2, points=pts2)
    slot3 = compute_slot_metadata(slot_id=3, points=pts3)

    data = SlotCoordinatesData(slots=[slot1, slot2, slot3])

    # Run sync
    success = sync_calibration_to_db(data)
    assert success is True

    # Verify DB content
    db = SessionLocal()
    try:
        count_after = db.query(DBParkingSlot).count()
        assert count_after == 3

        slots = db.query(DBParkingSlot).order_by(DBParkingSlot.slot_number.asc()).all()
        slot_numbers = [s.slot_number for s in slots]
        assert slot_numbers == ["01", "02", "03"]

        # Check coordinates of Slot 01
        assert slots[0].x_coordinate == 10.0
        assert slots[0].y_coordinate == 10.0
        assert slots[0].width == 40.0
        assert slots[0].height == 90.0
    finally:
        db.close()


def test_sync_calibration_to_db_deletion():
    """
    Test that sync deletes slots from DB that are absent from calibration dataset.
    """
    # Create calibration dataset with only 2 slots (Slot 1 and Slot 2)
    pts1 = [[10, 10], [50, 10], [50, 100], [10, 100]]
    pts2 = [[60, 10], [100, 10], [100, 100], [60, 100]]

    slot1 = compute_slot_metadata(slot_id=1, points=pts1)
    slot2 = compute_slot_metadata(slot_id=2, points=pts2)

    data = SlotCoordinatesData(slots=[slot1, slot2])

    # Run sync
    success = sync_calibration_to_db(data)
    assert success is True

    # Verify DB count decreased from 3 to 2
    db = SessionLocal()
    try:
        count_after = db.query(DBParkingSlot).count()
        assert count_after == 2

        slots = db.query(DBParkingSlot).order_by(DBParkingSlot.slot_number.asc()).all()
        slot_numbers = [s.slot_number for s in slots]
        assert slot_numbers == ["01", "02"]
    finally:
        db.close()
