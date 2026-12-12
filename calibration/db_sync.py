"""
Database Synchronization Module for Parking Slot Calibration.
Connects calibration JSON outputs directly to the SQLite database via existing CRUD functions.
"""

import logging
from typing import Optional
from .schema import SlotCoordinatesData

logger = logging.getLogger(__name__)


def sync_calibration_to_db(data: SlotCoordinatesData) -> bool:
    """
    Synchronizes calibrated slot_coordinates.json data into SQLite database
    using existing SessionLocal and bulk_calibrate_parking_slots CRUD function.
    Prints and logs detailed validation checkpoints.
    """
    db = None
    try:
        # 1. Number of slots loaded from slot_coordinates.json
        json_slot_count = len(data.slots) if data and data.slots else 0
        print(f"Loaded calibration JSON:\n{json_slot_count} slots\n")
        logger.info(f"Loaded calibration JSON: {json_slot_count} slots")

        from backend.app.database import SessionLocal
        from backend.app.models.parking_slot import ParkingSlot
        from backend.app.crud.parking_slot import bulk_calibrate_parking_slots

        # Create session
        db = SessionLocal()

        # 2. Database slot count BEFORE synchronization
        db_before_count = db.query(ParkingSlot).count()
        print(f"Database before sync:\n{db_before_count} slots\n")
        logger.info(f"Database before sync: {db_before_count} slots")

        # Convert JSON slots into format expected by bulk_calibrate_parking_slots
        slots_data = []
        for slot in data.slots:
            slot_num = f"{slot.slot_id:02d}" if isinstance(slot.slot_id, int) or (isinstance(slot.slot_id, str) and slot.slot_id.isdigit()) else str(slot.slot_id)
            # Extract axis-aligned bounding box or position coordinates
            if slot.bounding_box and len(slot.bounding_box) >= 4:
                x = float(slot.bounding_box[0])
                y = float(slot.bounding_box[1])
                w = float(slot.bounding_box[2])
                h = float(slot.bounding_box[3])
            elif slot.points:
                x = float(min(p[0] for p in slot.points))
                y = float(min(p[1] for p in slot.points))
                w = float(max(p[0] for p in slot.points) - x)
                h = float(max(p[1] for p in slot.points) - y)
            else:
                x, y, w, h = 0.0, 0.0, 0.0, 0.0
            
            slots_data.append({
                "slot_number": slot_num,
                "x_coordinate": x,
                "y_coordinate": y,
                "width": w,
                "height": h,
            })

        # 3. Number of slots passed into bulk_calibrate_parking_slots()
        print(f"Synchronizing:\n{len(slots_data)} slots\n")
        logger.info(f"Synchronizing: {len(slots_data)} slots")

        # Call existing CRUD bulk calibration function
        updated_slots, updated_count, inserted_count, deleted_count = bulk_calibrate_parking_slots(db, slots_data)

        # 4. How many slots are Updated, Inserted, Deleted
        print(f"Updated:\n{updated_count}\n\nInserted:\n{inserted_count}\n\nDeleted:\n{deleted_count}\n")
        logger.info(f"Updated: {updated_count}, Inserted: {inserted_count}, Deleted: {deleted_count}")

        # 5. Database slot count AFTER synchronization
        db_after_count = db.query(ParkingSlot).count()
        print(f"Database after sync:\n{db_after_count} slots\n")
        logger.info(f"Database after sync: {db_after_count} slots")

        # 6. Verify slot numbers
        db_slots = db.query(ParkingSlot).order_by(ParkingSlot.slot_number.asc()).all()
        slot_ids = [s.slot_number for s in db_slots]
        print("Database slot IDs:")
        for sid in slot_ids:
            print(sid)
        logger.info(f"Database slot IDs: {', '.join(slot_ids)}")

        print("\nDatabase updated successfully.")
        logger.info("Database updated successfully.")

        return True

    except Exception as exc:
        if db:
            try:
                db.rollback()
            except Exception:
                pass
        err_msg = f"Failed to synchronize calibration with database: {exc}"
        print(f"ERROR: {err_msg}")
        logger.error(err_msg, exc_info=True)
        raise exc
    finally:
        if db:
            try:
                db.close()
            except Exception:
                pass

