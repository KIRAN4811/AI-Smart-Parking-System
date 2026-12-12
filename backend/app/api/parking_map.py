"""
REST API Endpoints for Fixed Parking Map
Provides endpoints for retrieving slot lists, summary statistics, and updating slot status.
"""

from fastapi import APIRouter, Depends, HTTPException, status, Query
from sqlalchemy.orm import Session
from typing import List, Optional

from backend.app.database import get_db
from backend.app.schemas.parking_slot import (
    ParkingSlotResponse,
    ParkingSlotUpdate,
    ParkingSlotCoordinateUpdate,
    ParkingSlotBulkCalibrateRequest,
    ParkingSummaryResponse,
    ParkingRecommendationResponse
)
from backend.app.crud.parking_slot import (
    get_all_parking_slots,
    get_parking_slot_by_number,
    update_parking_slot_status,
    update_parking_slot_coordinates,
    bulk_calibrate_parking_slots,
    get_parking_summary
)
from backend.app.services.guidance_service import ParkingGuidanceEngine

router = APIRouter(tags=["Fixed Parking Map"])


@router.get(
    "/parking-slots",
    response_model=List[ParkingSlotResponse],
    summary="Get All Parking Slots",
    description="Retrieves list of all 42 fixed parking slots with coordinates and status."
)
def get_parking_slots(db: Session = Depends(get_db)):
    """
    Returns every parking slot in the facility.
    """
    raw_slots = get_all_parking_slots(db)
    response_slots = []
    for slot in raw_slots:
        x = slot.x_coordinate
        y = slot.y_coordinate
        w = slot.width
        h = slot.height

        if x > 100.0 or y > 100.0:
            x = round((x / 1254.0) * 100.0, 3)
            y = round((y / 1254.0) * 100.0, 3)
            w = round((w / 1254.0) * 100.0, 3)
            h = round((h / 1254.0) * 100.0, 3)

        response_slots.append(
            ParkingSlotResponse(
                id=slot.id,
                slot_number=slot.slot_number,
                status=slot.status,
                x_coordinate=x,
                y_coordinate=y,
                width=w,
                height=h,
                updated_at=slot.updated_at
            )
        )
    return response_slots



@router.get(
    "/parking-summary",
    response_model=ParkingSummaryResponse,
    summary="Get Parking Facility Summary",
    description="Retrieves summary count statistics for total, available (Blue), and occupied (Red) slots."
)
def get_parking_summary_stats(db: Session = Depends(get_db)):
    """
    Returns summary counters for parking map dashboard.
    """
    from backend.app.models.reservation import Reservation
    from backend.app.repositories.setting_repo import SettingRepository
    cur_session = SettingRepository(db).get_all_as_dict().get("current_session_id", "default_session")
    active_res_slots = set()
    try:
        active_res = db.query(Reservation).filter(
            Reservation.status == "ACTIVE",
            Reservation.session_id == cur_session
        ).all()
        for r in active_res:
            if r.parking_slot:
                active_res_slots.add(r.parking_slot.slot_number)
    except Exception:
        pass

    summary = get_parking_summary(db)
    all_slots = get_all_parking_slots(db)
    for s in all_slots:
        if (s.status or "").lower() != "occupied" and s.slot_number in active_res_slots:
            s.status = "reserved"

    guidance = ParkingGuidanceEngine.get_instance().recommend_slot(all_slots, "nearest")
    summary["recommended_slot_number"] = guidance.get("recommended_slot_number")
    return summary


@router.get(
    "/parking-recommendation",
    response_model=ParkingRecommendationResponse,
    summary="Get Smart Parking Slot Recommendation",
    description="Returns the best available parking slot based on selected guidance strategy (nearest, sequential, zone_priority)."
)
def get_parking_recommendation(
    strategy: Optional[str] = Query(None, description="Guidance strategy (nearest, available_first, zone_a)"),
    db: Session = Depends(get_db)
):
    """
    Computes intelligent parking guidance recommendation.
    """
    from backend.app.repositories.setting_repo import SettingRepository
    from backend.app.models.reservation import Reservation

    db_settings = SettingRepository(db).get_all_as_dict()
    if not strategy:
        strategy = db_settings.get("recommendation_strategy", "nearest")

    cur_session = db_settings.get("current_session_id", "default_session")

    active_res_slots = set()
    try:
        active_res = db.query(Reservation).filter(
            Reservation.status == "ACTIVE",
            Reservation.session_id == cur_session
        ).all()
        for r in active_res:
            if r.parking_slot:
                active_res_slots.add(r.parking_slot.slot_number)
    except Exception:
        pass

    all_slots = get_all_parking_slots(db)
    for s in all_slots:
        if (s.status or "").lower() != "occupied" and s.slot_number in active_res_slots:
            s.status = "reserved"

    guidance = ParkingGuidanceEngine.get_instance().recommend_slot(all_slots, strategy)
    return guidance


@router.post(
    "/parking-slots/calibrate",
    response_model=List[ParkingSlotResponse],
    summary="Bulk Calibrate Parking Slot Coordinates",
    description="Saves updated slot coordinates into SQLite database."
)
def calibrate_parking_slots(
    payload: ParkingSlotBulkCalibrateRequest,
    db: Session = Depends(get_db)
):
    """
    Persists calibrated slot positions in SQLite database.
    """
    try:
        slots_data = [slot.model_dump() for slot in payload.slots]
        updated_slots, _, _, _ = bulk_calibrate_parking_slots(db, slots_data)
        return updated_slots
    except Exception as exc:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to persist slot calibration in database: {str(exc)}"
        )


@router.put(
    "/parking-slots/{slot_number}",
    response_model=ParkingSlotResponse,
    summary="Update Parking Slot Status",
    description="Updates only the status of a specific parking slot ('available' or 'occupied')."
)
def update_slot_status_endpoint(
    slot_number: str,
    payload: ParkingSlotUpdate,
    db: Session = Depends(get_db)
):
    """
    Updates status for slot identified by slot_number (e.g. '01').
    """
    updated_slot = update_parking_slot_status(db, slot_number, payload.status.value)
    
    if not updated_slot:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Parking slot '{slot_number}' not found."
        )

    return updated_slot

