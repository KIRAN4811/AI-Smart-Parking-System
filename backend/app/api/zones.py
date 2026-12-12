"""
API Router for Multi-Camera & Multi-Parking Zone Support
Provides endpoints to list parking zones, query per-zone slot statuses, and retrieve camera feeds.
"""

import logging
from typing import List, Optional
from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from backend.app.database import get_db
from backend.app.models.parking_area import ParkingArea
from backend.app.models.parking_slot import ParkingSlot
from backend.app.schemas.parking_area import ParkingAreaResponse, ZoneSummaryResponse
from backend.app.schemas.parking_slot import ParkingSlotResponse, ParkingRecommendationResponse
from backend.app.services.guidance_service import ParkingGuidanceEngine

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/api/zones", tags=["Parking Zones & Multi-Camera"])


@router.get(
    "",
    response_model=List[ParkingAreaResponse],
    summary="List All Parking Zones",
    description="Retrieves a list of all configured parking zones with associated camera metadata and statuses."
)
def list_parking_zones(db: Session = Depends(get_db)):
    zones = db.query(ParkingArea).all()
    return zones


@router.get(
    "/{zone_id}",
    response_model=ParkingAreaResponse,
    summary="Get Specific Parking Zone Details"
)
def get_parking_zone(zone_id: int, db: Session = Depends(get_db)):
    zone = db.query(ParkingArea).filter(ParkingArea.id == zone_id).first()
    if not zone:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=f"Parking zone ID {zone_id} not found.")
    return zone


@router.get(
    "/{zone_id}/slots",
    response_model=List[ParkingSlotResponse],
    summary="Get Parking Slots for Specific Zone"
)
def get_zone_slots(zone_id: int, db: Session = Depends(get_db)):
    zone = db.query(ParkingArea).filter(ParkingArea.id == zone_id).first()
    if not zone:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=f"Parking zone ID {zone_id} not found.")
    
    slots = db.query(ParkingSlot).filter(ParkingSlot.parking_area_id == zone_id).order_by(ParkingSlot.slot_number).all()
    return slots


@router.get(
    "/{zone_id}/summary",
    response_model=ZoneSummaryResponse,
    summary="Get Occupancy Summary for Specific Zone"
)
def get_zone_summary(zone_id: int, db: Session = Depends(get_db)):
    zone = db.query(ParkingArea).filter(ParkingArea.id == zone_id).first()
    if not zone:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=f"Parking zone ID {zone_id} not found.")

    slots = db.query(ParkingSlot).filter(ParkingSlot.parking_area_id == zone_id).all()
    total = len(slots)
    occupied = len([s for s in slots if (s.status or "available").lower() == "occupied"])
    available = total - occupied

    guidance = ParkingGuidanceEngine.get_instance().recommend_slot(slots, "nearest")

    return {
        "zone_id": zone.id,
        "zone_name": zone.name,
        "camera_id": zone.camera_id,
        "camera_status": zone.camera_status,
        "total_slots": total,
        "available_slots": available,
        "occupied_slots": occupied,
        "recommended_slot_number": guidance.get("recommended_slot_number")
    }


@router.get(
    "/{zone_id}/recommendation",
    response_model=ParkingRecommendationResponse,
    summary="Get Smart Slot Recommendation for Specific Zone"
)
def get_zone_recommendation(
    zone_id: int,
    strategy: str = "nearest",
    db: Session = Depends(get_db)
):
    zone = db.query(ParkingArea).filter(ParkingArea.id == zone_id).first()
    if not zone:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=f"Parking zone ID {zone_id} not found.")

    slots = db.query(ParkingSlot).filter(ParkingSlot.parking_area_id == zone_id).all()
    guidance = ParkingGuidanceEngine.get_instance().recommend_slot(slots, strategy)
    return guidance
