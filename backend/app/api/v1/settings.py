from fastapi import APIRouter, Depends, status
from sqlalchemy.orm import Session

from backend.app.database import get_db
from backend.app.schemas.setting import SystemSettingOut, SystemSettingUpdate
from backend.app.services.setting_service import SettingService

router = APIRouter(prefix="/settings", tags=["System Settings"])


@router.get("", response_model=SystemSettingOut, summary="Get System Settings")
async def get_system_settings(db: Session = Depends(get_db)):
    """
    Retrieve active system configuration values (YOLO model path, confidence, timeouts, capacity, theme).
    """
    service = SettingService(db)
    return service.get_settings()


@router.put("", response_model=SystemSettingOut, summary="Update System Settings")
async def update_system_settings(
    payload: SystemSettingUpdate,
    db: Session = Depends(get_db)
):
    """
    Update system configuration values stored in SQLite database.
    """
    service = SettingService(db)
    return service.update_settings(payload)


@router.post("/reset", response_model=SystemSettingOut, summary="Reset System Settings to Defaults")
async def reset_system_settings(db: Session = Depends(get_db)):
    """
    Reset system settings back to original factory defaults.
    """
    service = SettingService(db)
    return service.reset_to_defaults()
