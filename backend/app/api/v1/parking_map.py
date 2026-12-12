from fastapi import APIRouter, HTTPException, status
from backend.app.schemas.parking_map import ParkingMapSchema
from backend.app.services.parking_map_service import ParkingMapManager

router = APIRouter(prefix="/parking-map", tags=["Parking Map"])


@router.get("", response_model=ParkingMapSchema, summary="Get Fixed Parking Map Metadata")
async def get_fixed_parking_map():
    """
    Returns the permanent fixed parking map metadata configuration,
    including defined slot IDs, pixel coordinates, dimensions, and current statuses.
    """
    try:
        manager = ParkingMapManager.get_instance()
        return manager.get_parking_map()
    except Exception as exc:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to retrieve parking map configuration: {str(exc)}"
        )
