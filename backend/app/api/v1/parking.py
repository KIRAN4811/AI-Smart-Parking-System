from fastapi import APIRouter, Query, UploadFile, File
from typing import List
from backend.app.schemas.parking import ParkingSlotOut, SyncParkingStatusRequest

router = APIRouter(prefix="/parking", tags=["Parking Management"])


@router.get("/status", response_model=List[ParkingSlotOut], summary="Get Live Parking Status")
async def get_parking_status(area_id: int = Query(1, description="Parking Area ID")):
    """
    Retrieve real-time parking slot availability and coordinate mappings.
    In Version 1, UI states returned are strictly AVAILABLE or OCCUPIED.
    (Phase 0 stub response)
    """
    return [
        {
            "id": 1,
            "parking_area_id": area_id,
            "slot_number": "A-101",
            "status": "AVAILABLE",
            "coordinates": '{"x": 100, "y": 150, "width": 80, "height": 120}',
            "created_at": "2026-07-26T00:00:00"
        },
        {
            "id": 2,
            "parking_area_id": area_id,
            "slot_number": "A-102",
            "status": "OCCUPIED",
            "coordinates": '{"x": 200, "y": 150, "width": 80, "height": 120}',
            "created_at": "2026-07-26T00:00:00"
        },
        {
            "id": 3,
            "parking_area_id": area_id,
            "slot_number": "A-103",
            "status": "AVAILABLE",
            "coordinates": '{"x": 300, "y": 150, "width": 80, "height": 120}',
            "created_at": "2026-07-26T00:00:00"
        }
    ]


@router.post("/image", summary="Upload Parking Area Image")
async def upload_parking_image(file: UploadFile = File(...)):
    """
    Upload parking map/camera frame image for slot setup or manual inspection.
    (Phase 0 stub response)
    """
    return {
        "filename": file.filename,
        "status": "uploaded",
        "file_url": f"/static/images/uploads/{file.filename}"
    }


@router.post("/sync", summary="Sync Live Parking Slot Statuses")
async def sync_parking_status(payload: SyncParkingStatusRequest):
    """
    Sync parking status updates from manual admin toggle or detection pipeline.
    (Phase 0 stub response)
    """
    return {
        "area_id": payload.area_id,
        "updated_slots_count": len(payload.slot_updates),
        "status": "synchronized"
    }
