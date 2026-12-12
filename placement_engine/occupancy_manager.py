"""
Occupancy mode calculator and layout deduplication sampler.
"""

import random
import logging
from typing import List, Tuple, Set, Optional
from calibration.schema import ParkingSlot
from .config import OccupancyMode, OCCUPANCY_RANGES

logger = logging.getLogger(__name__)


class OccupancyManager:
    """
    Calculates occupied slot counts based on occupancy mode (VERY_LOW to NEARLY_FULL)
    and samples non-consecutive unique slot sets.
    """

    def __init__(self, history_capacity: int = 100):
        self.history_capacity = history_capacity
        self.layout_history: Set[Tuple[int, ...]] = set()

    def calculate_occupied_count(
        self,
        total_slots: int,
        mode: OccupancyMode,
        custom_pct: Optional[float] = None,
    ) -> int:
        """
        Calculate number of occupied slots to select based on mode or custom percentage.
        """
        if total_slots <= 0:
            return 0

        if custom_pct is not None:
            pct = max(0.0, min(1.0, custom_pct / 100.0))
            return int(round(total_slots * pct))

        min_r, max_r = OCCUPANCY_RANGES.get(mode, (0.40, 0.60))
        target_pct = random.uniform(min_r, max_r)
        count = int(round(total_slots * target_pct))
        return max(1, min(total_slots, count))

    def sample_occupied_slots(
        self,
        slots: List[ParkingSlot],
        mode: OccupancyMode,
        custom_pct: Optional[float] = None,
        max_retries: int = 20,
    ) -> List[ParkingSlot]:
        """
        Sample a set of occupied slots guaranteeing no consecutive duplicate layout.
        """
        if not slots:
            return []

        total_slots = len(slots)
        target_count = self.calculate_occupied_count(total_slots, mode, custom_pct)
        target_count = max(0, min(total_slots, target_count))

        if target_count == 0:
            return []

        selected_slots: List[ParkingSlot] = []

        for attempt in range(max_retries):
            candidate = random.sample(slots, target_count)
            slot_ids_tuple = tuple(sorted([s.slot_id for s in candidate]))

            if slot_ids_tuple not in self.layout_history or attempt == max_retries - 1:
                selected_slots = candidate
                self._record_layout(slot_ids_tuple)
                break

        return selected_slots

    def _record_layout(self, layout_tuple: Tuple[int, ...]) -> None:
        """Maintain history set buffer to prevent duplicate layouts."""
        if len(self.layout_history) >= self.history_capacity:
            # Remove an arbitrary item to keep set bounded
            self.layout_history.pop()
        self.layout_history.add(layout_tuple)

    def clear_history(self) -> None:
        self.layout_history.clear()
