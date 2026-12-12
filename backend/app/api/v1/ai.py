from fastapi import APIRouter, UploadFile, File, Depends
from sqlalchemy.orm import Session
from backend.app.database import get_db
from backend.app.schemas.ai import AIDetectionResponse
from backend.app.services.ai_service import ai_service
from backend.app.crud.parking_slot import get_all_parking_slots

router = APIRouter(prefix="/ai", tags=["AI Detection Integration"])


@router.post("/detect", summary="Detect Parking Occupancy via AI")
async def detect_parking_occupancy(
    file: UploadFile = File(...),
    db: Session = Depends(get_db)
):
    """
    Submit parking image frame, run YOLO model (best.pt), update parking slot DB records,
    and return total slots, available slots, occupied slots, occupancy percentage, and slot-by-slot statuses.
    """
    pred_res = await ai_service.predict_occupancy(file, db=db)
    
    slots = get_all_parking_slots(db)
    slot_by_slot_status = [
        {
            "slot_id": s.id,
            "slot_number": s.slot_number,
            "status": s.status.upper(),
            "confidence": 0.95,
            "bbox": {
                "x_min": s.x_coordinate,
                "y_min": s.y_coordinate,
                "x_max": s.x_coordinate + s.width,
                "y_max": s.y_coordinate + s.height
            }
        }
        for s in slots
    ]

    return {
        "success": True,
        "filename": pred_res.filename,
        "prediction_image": pred_res.prediction_image,
        "total_slots": pred_res.total_slots,
        "available_slots": pred_res.available_slots,
        "occupied_slots": pred_res.occupied_slots,
        "occupancy_percentage": pred_res.occupancy_percentage,
        "slot_by_slot_status": slot_by_slot_status,
        "slot_status_list": slot_by_slot_status,
        "recommended_slot": pred_res.recommended_slot,
        "recommended_slot_number": pred_res.recommended_slot_number,
        "updated_map": pred_res.updated_map
    }

