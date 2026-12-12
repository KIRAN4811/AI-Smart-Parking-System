"""
REST API Endpoints for Reservation Module (Phase 5.1 Backend Foundation)
Exposes POST, GET, PUT, DELETE endpoints for reservation management.
"""

from fastapi import APIRouter, Depends, Query, status, HTTPException
from typing import List, Optional
from sqlalchemy.orm import Session

from backend.app.database import get_db
from backend.app.schemas.reservation import (
    ReservationCreate,
    ReservationResponse,
    ReservationCancelResponse
)
from backend.app.services.reservation_service import ReservationService

router = APIRouter(prefix="/reservations", tags=["Reservations"])


@router.post("", response_model=ReservationResponse, status_code=status.HTTP_201_CREATED, summary="Create Reservation")
@router.post("/", response_model=ReservationResponse, status_code=status.HTTP_201_CREATED, summary="Create Reservation (Trailing Slash)", include_in_schema=False)
async def create_reservation_endpoint(
    payload: ReservationCreate,
    db: Session = Depends(get_db)
):
    """
    Create a new parking slot reservation.
    Validates that slot exists and is AVAILABLE, generates human-readable ID (RES-000001),
    and updates parking slot state to RESERVED.
    """
    service = ReservationService(db)
    return service.create_reservation(payload)


@router.get("", response_model=List[ReservationResponse], summary="Return All Reservations")
@router.get("/", response_model=List[ReservationResponse], summary="Return All Reservations (Trailing Slash)", include_in_schema=False)
async def get_all_reservations_endpoint(
    status: Optional[str] = Query(None, description="Filter by status: ACTIVE, CANCELLED, COMPLETED, PENDING, CONFIRMED, EXPIRED"),
    search: Optional[str] = Query(None, description="Search query by driver, vehicle, phone, or reservation ID"),
    current_session_only: bool = Query(False, description="Filter reservations to the active parking session only"),
    skip: int = Query(0, ge=0, description="Offset pagination skip"),
    limit: int = Query(100, ge=1, le=500, description="Pagination limit"),
    db: Session = Depends(get_db)
):
    """
    Return list of all reservations with optional status filter, search query, and session filtering.
    """
    service = ReservationService(db)
    return service.get_all_reservations(
        skip=skip,
        limit=limit,
        status_filter=status,
        search_query=search,
        current_session_only=current_session_only
    )


@router.get("/{reservation_id}", response_model=ReservationResponse, summary="Return Single Reservation")
async def get_reservation_endpoint(
    reservation_id: str,
    db: Session = Depends(get_db)
):
    """
    Return details for a single reservation by reservation_id (e.g. 'RES-000001') or numeric database ID.
    """
    service = ReservationService(db)
    return service.get_reservation(reservation_id)


@router.put("/{reservation_id}/cancel", response_model=ReservationCancelResponse, summary="Cancel Reservation (PUT)")
@router.post("/{reservation_id}/cancel", response_model=ReservationCancelResponse, summary="Cancel Reservation (POST Alias)", include_in_schema=False)
async def cancel_reservation_endpoint(
    reservation_id: str,
    db: Session = Depends(get_db)
):
    """
    Cancel an active reservation and release associated parking slot (RESERVED -> AVAILABLE).
    """
    service = ReservationService(db)
    return service.cancel_reservation(reservation_id)


@router.delete("/{reservation_id}", summary="Delete Reservation")
async def delete_reservation_endpoint(
    reservation_id: str,
    db: Session = Depends(get_db)
):
    """
    Delete a reservation record from the database and release slot if reserved.
    """
    service = ReservationService(db)
    return service.delete_reservation(reservation_id)
