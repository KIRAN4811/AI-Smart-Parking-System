import json
import os
import logging
from typing import Optional, Dict, List, Any
from backend.app.schemas.parking_map import ParkingMapSchema, ParkingSlotSchema, SlotStatusEnum
from backend.app.config import settings

logger = logging.getLogger("smart_parking")


class ParkingMapManager:
    """
    Singleton service manager for loading, serving, and updating
    the permanent fixed parking map layout configuration.
    """
    _instance: Optional["ParkingMapManager"] = None
    _map_data: Optional[ParkingMapSchema] = None

    def __init__(self):
        if ParkingMapManager._instance is not None:
            raise RuntimeError("ParkingMapManager is a singleton. Use get_instance().")

    @classmethod
    def get_instance(cls) -> "ParkingMapManager":
        if cls._instance is None:
            cls._instance = cls()
        return cls._instance

    def _convert_calibration_to_schema(self, calib_data: Dict[str, Any]) -> ParkingMapSchema:
        """
        Converts calibration JSON structure (slot_coordinates.json)
        into standard ParkingMapSchema & ParkingSlotSchema objects.
        """
        metadata = calib_data.get("metadata", {})
        raw_slots = calib_data.get("slots", [])

        slots: List[ParkingSlotSchema] = []
        for slot in raw_slots:
            raw_id = slot.get("slot_id")
            if isinstance(raw_id, int) or (isinstance(raw_id, str) and str(raw_id).isdigit()):
                num_val = int(raw_id)
                slot_id_str = f"{num_val:02d}" if num_val < 100 else str(num_val)
            else:
                slot_id_str = str(raw_id)

            slot_name = slot.get("slot_name") or f"Slot-{slot_id_str}"

            bbox = slot.get("bounding_box")
            if bbox and len(bbox) >= 4:
                x, y, w, h = bbox[0], bbox[1], bbox[2], bbox[3]
            else:
                pts = slot.get("points", [])
                if pts:
                    x = min(p[0] for p in pts)
                    y = min(p[1] for p in pts)
                    w = max(p[0] for p in pts) - x
                    h = max(p[1] for p in pts) - y
                else:
                    x, y, w, h = 0, 0, 0, 0

            slots.append(ParkingSlotSchema(
                slot_id=slot_id_str,
                slot_name=slot_name,
                x_coordinate=int(round(x)),
                y_coordinate=int(round(y)),
                width=int(round(w)),
                height=int(round(h)),
                status=SlotStatusEnum.AVAILABLE
            ))

        total_slots = len(slots)
        map_id = metadata.get("map_id", "MAP_CALIBRATED_ZONE")
        area_name = metadata.get("area_name", f"Main Entrance Parking - {total_slots} Slots Zone")
        img_w = int(metadata.get("image_width", 1254))
        img_h = int(metadata.get("image_height", 1254))

        return ParkingMapSchema(
            map_id=map_id,
            area_name=area_name,
            total_slots=total_slots,
            image_width=img_w,
            image_height=img_h,
            slots=slots
        )

    def load_config(self, config_path: Optional[str] = None) -> ParkingMapSchema:
        """
        Loads and validates the fixed parking map configuration.
        Uses slot_coordinates.json (calibration data) as the primary source of truth.
        Falls back to parking_map_config.json if calibration data is unavailable.
        """
        calib_path = getattr(settings, "SLOT_COORDINATES_PATH", "slot_coordinates.json")
        fallback_path = config_path or settings.PARKING_MAP_CONFIG_PATH

        # If config_path explicitly points to an existing file, check its format
        if config_path and os.path.exists(config_path):
            try:
                with open(config_path, "r", encoding="utf-8") as f:
                    data = json.load(f)
                if "metadata" in data and "slots" in data:
                    self._map_data = self._convert_calibration_to_schema(data)
                    logger.info(f"Loaded calibrated parking map '{self._map_data.map_id}' from explicit path: {config_path}. Total slots: {self._map_data.total_slots}")
                    return self._map_data
                elif "map_id" in data and "slots" in data:
                    self._map_data = ParkingMapSchema(**data)
                    logger.info(f"Loaded fixed parking map '{self._map_data.map_id}' from explicit config path: {config_path}. Total slots: {self._map_data.total_slots}")
                    return self._map_data
            except Exception as exc:
                logger.warning(f"Failed to load map data from explicit path {config_path}: {exc}")

        # Primary source of truth: slot_coordinates.json
        if os.path.exists(calib_path):
            try:
                with open(calib_path, "r", encoding="utf-8") as f:
                    calib_data = json.load(f)
                self._map_data = self._convert_calibration_to_schema(calib_data)
                logger.info(f"Calibration parking map '{self._map_data.map_id}' loaded successfully from {calib_path}. Total slots: {self._map_data.total_slots}")
                return self._map_data
            except Exception as exc:
                logger.warning(f"Failed to load calibration data from {calib_path}: {exc}. Falling back to config file.")

        # Backward compatibility fallback: parking_map_config.json
        if not os.path.exists(fallback_path):
            logger.error(f"Parking map config file not found at: {fallback_path}")
            raise FileNotFoundError(f"Parking map configuration file missing: {fallback_path}")

        try:
            with open(fallback_path, "r", encoding="utf-8") as f:
                data = json.load(f)
            
            self._map_data = ParkingMapSchema(**data)
            logger.info(f"Fixed Parking Map '{self._map_data.map_id}' loaded successfully from fallback: {fallback_path}. Total slots: {self._map_data.total_slots}")
            return self._map_data

        except Exception as exc:
            logger.error(f"Failed to load or validate parking map configuration: {exc}")
            raise exc

    def get_parking_map(self) -> ParkingMapSchema:
        """
        Returns the current fixed parking map schema.
        Loads default configuration if not already loaded.
        """
        if self._map_data is None:
            self.load_config()
        return self._map_data

    def get_slot_by_id(self, slot_id: str) -> Optional[ParkingSlotSchema]:
        """
        Retrieves a specific parking slot definition by its unique ID.
        """
        map_schema = self.get_parking_map()
        for slot in map_schema.slots:
            if slot.slot_id == slot_id:
                return slot
        return None

    def update_slot_statuses(self, status_map: Dict[str, SlotStatusEnum]) -> ParkingMapSchema:
        """
        Updates slot statuses in memory using a dictionary of slot_id -> status.
        Coordinates and other attributes remain strictly fixed.
        """
        map_schema = self.get_parking_map()
        for slot in map_schema.slots:
            if slot.slot_id in status_map:
                slot.status = status_map[slot.slot_id]
        return map_schema

    def synchronize_prediction_results(
        self, 
        available_count: int, 
        occupied_count: int, 
        detected_boxes: Optional[List[Dict[str, Any]]] = None
    ) -> ParkingMapSchema:
        """
        Synchronizes AI prediction results with the fixed parking map slots.
        Matches detected bounding box center coordinates with fixed slot coordinates,
        or updates slot status values based on detection occupancy counts.
        Only status values (available/occupied) change; slot coordinates remain fixed.
        """
        map_schema = self.get_parking_map()
        status_updates: Dict[str, SlotStatusEnum] = {}

        if detected_boxes and len(detected_boxes) > 0:
            matched_slots = set()
            img_w = float(map_schema.image_width) if map_schema.image_width else 1536.0
            img_h = float(map_schema.image_height) if map_schema.image_height else 1024.0

            for box in detected_boxes:
                cx = box.get("cx", 0)
                cy = box.get("cy", 0)
                is_occ = box.get("is_occupied", False)
                status = SlotStatusEnum.OCCUPIED if is_occ else SlotStatusEnum.AVAILABLE

                best_slot_id = None
                best_score = -float("inf")

                for slot in map_schema.slots:
                    # Convert slot pixel coordinates to percentages for accurate comparison
                    slot_x_pct = (slot.x_coordinate / img_w) * 100.0 if img_w > 0 else float(slot.x_coordinate)
                    slot_y_pct = (slot.y_coordinate / img_h) * 100.0 if img_h > 0 else float(slot.y_coordinate)
                    slot_w_pct = (slot.width / img_w) * 100.0 if img_w > 0 else float(slot.width)
                    slot_h_pct = (slot.height / img_h) * 100.0 if img_h > 0 else float(slot.height)

                    slot_cx = slot_x_pct + (slot_w_pct / 2.0)
                    slot_cy = slot_y_pct + (slot_h_pct / 2.0)

                    inside = (slot_x_pct <= cx <= slot_x_pct + slot_w_pct) and (slot_y_pct <= cy <= slot_y_pct + slot_h_pct)
                    norm_dist = (((cx - slot_cx) / slot_w_pct) ** 2 + ((cy - slot_cy) / slot_h_pct) ** 2) ** 0.5
                    score = (5.0 if inside else 0.0) - norm_dist

                    if score > best_score:
                        best_score = score
                        best_slot_id = slot.slot_id

                if best_slot_id and best_slot_id not in matched_slots:
                    matched_slots.add(best_slot_id)
                    status_updates[best_slot_id] = status

            # Assign remaining unmatched slots as available
            for slot in map_schema.slots:
                if slot.slot_id not in status_updates:
                    status_updates[slot.slot_id] = SlotStatusEnum.AVAILABLE
        else:
            # Fallback count-based slot status mapping
            for idx, slot in enumerate(map_schema.slots):
                if idx < occupied_count:
                    status_updates[slot.slot_id] = SlotStatusEnum.OCCUPIED
                else:
                    status_updates[slot.slot_id] = SlotStatusEnum.AVAILABLE

        updated_map = self.update_slot_statuses(status_updates)
        logger.info(f"Synchronized fixed parking map slot statuses. Total: {len(map_schema.slots)}, Occupied: {occupied_count}, Available: {available_count}")
        return updated_map
