"""
Intelligent Parking Guidance & Recommendation Service
Modular strategy-based recommendation engine for real-time parking slot guidance.
Extensible architecture prepared for live CCTV streaming, multi-camera, and mobile integration.
"""

import math
import logging
from typing import List, Dict, Any, Optional, Tuple
from backend.app.models.parking_slot import ParkingSlot

logger = logging.getLogger(__name__)


class RecommendationStrategy:
    """Base Strategy Interface for Parking Slot Recommendation."""
    name: str = "base"

    def select_slot(self, available_slots: List[ParkingSlot]) -> Tuple[Optional[ParkingSlot], str]:
        raise NotImplementedError


class NearestEntranceStrategy(RecommendationStrategy):
    """
    Recommends available slot closest to main entrance gate (Bottom Center: x=50.0%, y=100.0%).
    """
    name = "nearest"

    def select_slot(self, available_slots: List[ParkingSlot]) -> Tuple[Optional[ParkingSlot], str]:
        if not available_slots:
            return None, "No available parking slots."

        entrance_x, entrance_y = 50.0, 100.0
        best_slot = None
        min_dist = float("inf")

        for slot in available_slots:
            # Euclidean distance in percentage coordinate space
            dx = slot.x_coordinate - entrance_x
            dy = slot.y_coordinate - entrance_y
            dist = math.sqrt(dx * dx + dy * dy)

            if dist < min_dist:
                min_dist = dist
                best_slot = slot

        reason = f"Closest available slot to Main Entrance (Slot #{best_slot.slot_number})" if best_slot else "None"
        return best_slot, reason


class SequentialStrategy(RecommendationStrategy):
    """
    Recommends lowest numerical available slot ID ('01', '02', etc.).
    """
    name = "sequential"

    def select_slot(self, available_slots: List[ParkingSlot]) -> Tuple[Optional[ParkingSlot], str]:
        if not available_slots:
            return None, "No available parking slots."

        sorted_slots = sorted(available_slots, key=lambda s: str(s.slot_number).zfill(2))
        best_slot = sorted_slots[0]
        return best_slot, f"First available sequential slot (Slot #{best_slot.slot_number})"


class ZonePriorityStrategy(RecommendationStrategy):
    """
    Recommends available slots prioritizing Zone A (Slots 01-10) -> Zone B (21-30) -> Zone C.
    """
    name = "zone_priority"

    def select_slot(self, available_slots: List[ParkingSlot]) -> Tuple[Optional[ParkingSlot], str]:
        if not available_slots:
            return None, "No available parking slots."

        # Preferred slot ordering
        pref_order = [f"{i:02d}" for i in range(1, 11)] + [f"{i:02d}" for i in range(21, 31)]
        
        slots_by_num = {s.slot_number: s for s in available_slots}
        for num in pref_order:
            if num in slots_by_num:
                return slots_by_num[num], f"Priority Zone slot (Slot #{num})"

        # Fallback to any available
        best_slot = available_slots[0]
        return best_slot, f"Available slot (Slot #{best_slot.slot_number})"


class ParkingGuidanceEngine:
    """
    Singleton Manager for Intelligent Parking Guidance & Recommendations.
    Supports pluggable strategies and extension hooks for future features (CCTV, Reservations, Mobile).
    """
    _instance: Optional['ParkingGuidanceEngine'] = None

    def __init__(self):
        self._strategies: Dict[str, RecommendationStrategy] = {
            "nearest": NearestEntranceStrategy(),
            "sequential": SequentialStrategy(),
            "zone_priority": ZonePriorityStrategy()
        }

    @classmethod
    def get_instance(cls) -> 'ParkingGuidanceEngine':
        if cls._instance is None:
            cls._instance = ParkingGuidanceEngine()
        return cls._instance

    def recommend_slot(
        self,
        all_slots: List[ParkingSlot],
        strategy_name: str = "nearest"
    ) -> Dict[str, Any]:
        """
        Executes smart slot selection algorithm based on specified strategy.
        """
        available_slots = [
            s for s in all_slots 
            if (getattr(s, "status", None) or (s.get("status") if isinstance(s, dict) else "available") or "available").lower() == "available"
        ]
        total_count = len(all_slots)
        available_count = len(available_slots)

        strategy = self._strategies.get(strategy_name.lower(), self._strategies["nearest"])
        recommended_slot, reason = strategy.select_slot(available_slots)

        result = {
            "recommended_slot_number": recommended_slot.slot_number if recommended_slot else None,
            "strategy_used": strategy.name,
            "guidance_reason": reason if recommended_slot else "No Available Slot",
            "x_coordinate": recommended_slot.x_coordinate if recommended_slot else None,
            "y_coordinate": recommended_slot.y_coordinate if recommended_slot else None,
            "available_slots_count": available_count,
            "total_slots_count": total_count
        }

        # Extensibility hooks logging
        self._trigger_extension_hooks(result)
        return result

    def _trigger_extension_hooks(self, guidance_data: Dict[str, Any]) -> None:
        """
        Clean extension point hooks for future modules:
        - CCTV Stream Overlay Sync
        - Mobile App Push Notification
        - Analytics Dashboard Counter
        """
        logger.debug(f"Guidance Engine Extension Hook Fired: Recommended #{guidance_data.get('recommended_slot_number')}")
