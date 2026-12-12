from fastapi import APIRouter, UploadFile, File, Depends, status
from sqlalchemy.orm import Session
from backend.app.database import get_db
from backend.app.schemas.ai import PredictResponse
from backend.app.services.ai_service import ai_service

router = APIRouter(tags=["AI Parking Prediction"])


@router.post(
    "/predict",
    response_model=PredictResponse,
    status_code=status.HTTP_200_OK,
    summary="Predict Parking Occupancy via YOLOv11 AI Model",
    description="Upload a parking image (jpg, jpeg, png). Returns detected slot statistics and annotated image URL."
)
async def predict_parking(
    file: UploadFile = File(..., description="Parking lot frame image (jpg, jpeg, png)"),
    db: Session = Depends(get_db)
):
    """
    API Controller for AI Parking Slot Occupancy Inference.
    Delegates processing to AIService.
    """
    return await ai_service.predict_occupancy(file, db=db)

