"""
Reservation Business Service Layer (Phase 5.1 Backend Foundation)
Handles slot availability validation, auto ID generation, reservation CRUD,
and parking slot database state synchronization.
"""

import re
from typing import List, Optional, Dict, Any
from datetime import datetime
from sqlalchemy.orm import Session
from fastapi import HTTPException, status

from backend.app.models.reservation import Reservation
from backend.app.models.parking_slot import ParkingSlot
from backend.app.schemas.reservation import (
    ReservationCreate,
    ReservationResponse,
    ReservationUpdate
)
from backend.app import crud

VEHICLE_NUMBER_REGEX = re.compile(r"^(?:[A-Z]{2} [0-9]{2} [A-Z]{2} [0-9]{4}|[A-Z]{2}[0-9]{2}[A-Z]{2}[0-9]{4})$")
MOBILE_NUMBER_REGEX = re.compile(r"^[0-9]{10}$")


class ReservationService:
    """
    Business Logic Service for Reservation Management.
    """

    def __init__(self, db: Session):
        self.db = db

    def validate_slot_exists(self, slot_id: int) -> ParkingSlot:
        """
        Validate that the target parking slot exists in the database.
        Checks by numeric ID or slot_number string.
        """
        slot = self.db.query(ParkingSlot).filter(ParkingSlot.id == slot_id).first()
        if not slot:
            # Fallback search by slot_number (e.g. "01", "02") if slot_id is provided
            slot_str = f"{slot_id:02d}" if isinstance(slot_id, int) else str(slot_id)
            slot = self.db.query(ParkingSlot).filter(ParkingSlot.slot_number == slot_str).first()

        if not slot:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail=f"Parking slot with ID '{slot_id}' does not exist."
            )
        return slot

    def validate_slot_available(self, slot: ParkingSlot) -> None:
        """
        Validate that the parking slot status is 'available'.
        """
        if slot.status.lower() != "available":
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=f"Parking slot '{slot.slot_number}' is not available for reservation (current status: {slot.status.upper()})."
            )

    def validate_input_fields(
        self,
        user_name: Optional[str],
        vehicle_number: Optional[str],
        phone_number: Optional[str] = None
    ) -> None:
        """
        Validate that user_name, vehicle_number, and phone_number are non-empty and correctly formatted strings.
        """
        if not user_name or not user_name.strip():
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="User name cannot be empty."
            )
        if not vehicle_number or not vehicle_number.strip():
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Vehicle number cannot be empty."
            )
        v_upper = vehicle_number.strip().upper()
        if not VEHICLE_NUMBER_REGEX.match(v_upper):
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Invalid vehicle number format. Required format: AA NN AA NNNN with optional spaces (e.g., AP 39 AB 1234 or AP39AB1234)."
            )
        if not phone_number or not isinstance(phone_number, str) or not MOBILE_NUMBER_REGEX.match(phone_number):
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Mobile number must contain exactly 10 digits."
            )

    def create_reservation(self, payload: ReservationCreate) -> Dict[str, Any]:
        """
        Create a new slot reservation, automatically generate human-readable ID (RES-000001),
        and update parking_slots database state from AVAILABLE to RESERVED.
        """
        target_slot_id = payload.slot_id or payload.parking_slot_id
        if target_slot_id is None:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Parking slot ID (slot_id) is required."
            )

        name = payload.user_name or payload.driver_name
        veh = payload.vehicle_number.strip().upper()

        # 1. Validation
        slot = self.validate_slot_exists(target_slot_id)
        self.validate_slot_available(slot)
        self.validate_input_fields(name, veh, payload.phone_number)

        # 2. Database Creation via CRUD
        reservation = crud.create_reservation(
            db=self.db,
            parking_slot_id=slot.id,
            user_name=name,
            vehicle_number=veh,
            phone_number=payload.phone_number,
            reservation_date=payload.reservation_date,
            reservation_start_time=payload.reservation_start_time,
            duration_minutes=payload.duration_minutes or 60,
            session_id=payload.session_id
        )

        # 3. Synchronize Parking Slot State: AVAILABLE -> RESERVED
        slot.status = "reserved"
        slot.updated_at = datetime.utcnow()
        self.db.commit()
        self.db.refresh(slot)

        return self._format_response(reservation)

    def get_reservation(self, reservation_id: str) -> Dict[str, Any]:
        """
        Fetch details of a single reservation by reservation_id or primary key ID.
        """
        res = crud.get_reservation(self.db, reservation_id)
        if not res:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail=f"Reservation with ID '{reservation_id}' not found."
            )
        return self._format_response(res)

    def get_all_reservations(
        self,
        skip: int = 0,
        limit: int = 100,
        status_filter: Optional[str] = None,
        search_query: Optional[str] = None,
        current_session_only: bool = False,
        session_id: Optional[str] = None
    ) -> List[Dict[str, Any]]:
        """
        Return all reservations with optional status filtering, search, and session scope filtering.
        """
        reservations = crud.get_all_reservations(
            db=self.db,
            skip=skip,
            limit=limit,
            status_filter=status_filter,
            search_query=search_query,
            current_session_only=current_session_only,
            session_id=session_id
        )
        return [self._format_response(r) for r in reservations]

    def cancel_reservation(self, reservation_id: str) -> Dict[str, Any]:
        """
        Cancel an active reservation and synchronize parking slot state: RESERVED -> AVAILABLE.
        """
        res = crud.get_reservation(self.db, reservation_id)
        if not res:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail=f"Reservation with ID '{reservation_id}' not found."
            )

        if res.status == "CANCELLED":
            return {
                "reservation_id": res.reservation_id,
                "status": "CANCELLED",
                "message": f"Reservation '{res.reservation_id}' is already cancelled."
            }

        updated_res = crud.cancel_reservation(self.db, reservation_id)

        return {
            "reservation_id": updated_res.reservation_id,
            "status": "CANCELLED",
            "message": f"Reservation '{updated_res.reservation_id}' has been cancelled successfully and parking slot released."
        }

    def delete_reservation(self, reservation_id: str) -> Dict[str, Any]:
        """
        Delete a reservation record from the database.
        """
        res = crud.get_reservation(self.db, reservation_id)
        if not res:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail=f"Reservation with ID '{reservation_id}' not found."
            )

        success = crud.delete_reservation(self.db, reservation_id)
        if not success:
            raise HTTPException(
                status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
                detail=f"Failed to delete reservation '{reservation_id}'."
            )

        return {
            "reservation_id": reservation_id,
            "status": "DELETED",
            "message": f"Reservation '{reservation_id}' deleted successfully."
        }

    def _format_response(self, res: Reservation) -> Dict[str, Any]:
        """Format Reservation SQLAlchemy object into response dictionary matching schema."""
        slot_num = res.parking_slot.slot_number if res.parking_slot else f"{res.parking_slot_id:02d}"
        return {
            "id": res.id,
            "reservation_id": res.reservation_id,
            "slot_id": res.parking_slot_id,
            "parking_slot_id": res.parking_slot_id,
            "slot_number": slot_num,
            "user_name": res.driver_name or "Guest Driver",
            "driver_name": res.driver_name or "Guest Driver",
            "vehicle_number": res.vehicle_number or "",
            "phone_number": res.phone_number,
            "reservation_date": res.reservation_date or res.created_at,
            "reservation_start_time": res.start_time or res.created_at,
            "reservation_status": res.status,
            "status": res.status,
            "session_id": res.session_id,
            "created_at": res.created_at,
            "updated_at": res.updated_at
        }
