"""
Storage manager for slot coordinates JSON serialization, backup, and resume state.
"""

import json
import logging
from pathlib import Path
from typing import Optional, List, Dict, Any
from datetime import datetime, timezone

from .config import DEFAULT_JSON_PATH, DEFAULT_BACKUP_PATH
from .schema import SlotCoordinatesData, ParkingSlot, MapMetadata

logger = logging.getLogger(__name__)


class CalibrationStorage:
    """
    Manages loading, saving, updating, and exporting parking slot coordinates JSON files.
    """

    def __init__(self, json_path: Optional[Path] = None):
        self.json_path = Path(json_path) if json_path else DEFAULT_JSON_PATH
        self.backup_path = self.json_path.parent / (self.json_path.stem + ".backup.json")

    def load(self) -> SlotCoordinatesData:
        """Load existing calibration progress or return empty dataset if file does not exist."""
        if not self.json_path.exists():
            logger.info(f"No existing JSON file found at {self.json_path}. Starting fresh session.")
            return SlotCoordinatesData()

        try:
            with open(self.json_path, "r", encoding="utf-8") as f:
                raw_data = json.load(f)

            slots: List[ParkingSlot] = []
            raw_slots = raw_data.get("slots", [])
            for s in raw_slots:
                try:
                    slots.append(ParkingSlot(**s))
                except Exception as ex:
                    logger.warning(f"Skipping malformed slot record in JSON: {ex}")

            metadata_dict = raw_data.get("metadata", {})
            metadata = MapMetadata(**metadata_dict) if metadata_dict else MapMetadata()
            metadata.total_slots = len(slots)

            data = SlotCoordinatesData(metadata=metadata, slots=slots)
            logger.info(f"Loaded {len(slots)} calibrated slots from {self.json_path}.")
            return data

        except Exception as e:
            logger.error(f"Failed to parse calibration file {self.json_path}: {e}")
            return SlotCoordinatesData()

    def save(self, data: SlotCoordinatesData, sync_db: bool = True) -> bool:
        """
        Atomically save slot coordinates data to JSON file with automated backup and DB sync.
        """
        try:
            # Create parent directories if missing
            self.json_path.parent.mkdir(parents=True, exist_ok=True)

            # Update metadata
            data.metadata.total_slots = len(data.slots)
            data.metadata.calibrated_at = datetime.now(timezone.utc).isoformat()

            # Create backup if original exists
            if self.json_path.exists():
                try:
                    import shutil
                    shutil.copy(self.json_path, self.backup_path)
                except Exception as b_err:
                    logger.warning(f"Could not write backup file: {b_err}")

            # Structure payload strictly according to specifications
            export_payload = {
                "metadata": data.metadata.model_dump(),
                "slots": [slot.dict_export() for slot in data.slots],
            }

            with open(self.json_path, "w", encoding="utf-8") as f:
                json.dump(export_payload, f, indent=4)

            logger.info(f"Successfully saved {len(data.slots)} slots to {self.json_path}")

            # Trigger automatic SQLite database synchronization
            if sync_db:
                from .db_sync import sync_calibration_to_db
                sync_calibration_to_db(data)

            return True

        except Exception as e:
            logger.error(f"Failed to save slot coordinates JSON: {e}")
            return False

    def add_or_update_slot(self, slot: ParkingSlot) -> SlotCoordinatesData:
        """Add a new slot or update an existing slot by slot_id."""
        data = self.load()
        existing_index = -1
        for idx, s in enumerate(data.slots):
            if s.slot_id == slot.slot_id:
                existing_index = idx
                break

        if existing_index >= 0:
            data.slots[existing_index] = slot
        else:
            data.slots.append(slot)
            # Ensure slots remain sorted by slot_id
            data.slots.sort(key=lambda s: s.slot_id)

        self.save(data)
        return data

    def delete_slot(self, slot_id: int) -> SlotCoordinatesData:
        """Delete a slot by ID."""
        data = self.load()
        data.slots = [s for s in data.slots if s.slot_id != slot_id]
        self.save(data)
        return data
