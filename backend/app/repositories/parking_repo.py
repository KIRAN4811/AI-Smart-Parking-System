from typing import List, Optional
from sqlalchemy.orm import Session
from backend.app.models.parking_area import ParkingArea
from backend.app.models.parking_slot import ParkingSlot


class ParkingRepository:
    """Data Access Repository for Parking Areas and Slots."""

    def __init__(self, db: Session):
        self.db = db

    def get_area_by_id(self, area_id: int) -> Optional[ParkingArea]:
        return self.db.query(ParkingArea).filter(ParkingArea.id == area_id).first()

    def get_all_areas(self) -> List[ParkingArea]:
        return self.db.query(ParkingArea).all()

    def get_slots_by_area(self, area_id: int) -> List[ParkingSlot]:
        return self.db.query(ParkingSlot).filter(ParkingSlot.parking_area_id == area_id).all()

    def get_slot_by_id(self, slot_id: int) -> Optional[ParkingSlot]:
        return self.db.query(ParkingSlot).filter(ParkingSlot.id == slot_id).first()

    def update_slot_status(self, slot_id: int, status: str) -> Optional[ParkingSlot]:
        slot = self.get_slot_by_id(slot_id)
        if slot:
            slot.status = status
            self.db.commit()
            self.db.refresh(slot)
        return slot
