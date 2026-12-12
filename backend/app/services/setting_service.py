from typing import Dict, Any
from sqlalchemy.orm import Session
from backend.app.repositories.setting_repo import SettingRepository
from backend.app.schemas.setting import SystemSettingOut, SystemSettingUpdate
from backend.app.config import settings as global_settings


class SettingService:
    """System Settings business logic service."""

    def __init__(self, db: Session):
        self.db = db
        self.repo = SettingRepository(db)

    def get_settings(self) -> SystemSettingOut:
        data = self.repo.get_all_as_dict()
        last_updated = self.repo.get_last_updated()
        return SystemSettingOut(
            yolo_model_path=data.get("yolo_model_path", global_settings.MODEL_PATH),
            confidence_threshold=float(data.get("confidence_threshold", global_settings.MODEL_CONFIDENCE)),
            inference_interval=int(data.get("inference_interval", 5)),
            max_reservation_duration=int(data.get("max_reservation_duration", 120)),
            parking_capacity=42,  # Read-only calibrated 42 slots
            reservation_timeout=int(data.get("reservation_timeout", 15)),
            recommendation_strategy=data.get("recommendation_strategy", "nearest"),
            reservation_enabled=str(data.get("reservation_enabled", "true")).lower() == "true",
            system_theme=data.get("system_theme", "dark"),
            updated_at=last_updated
        )

    def update_settings(self, payload: SystemSettingUpdate) -> SystemSettingOut:
        updates = {}
        if payload.yolo_model_path is not None:
            updates["yolo_model_path"] = payload.yolo_model_path
            global_settings.MODEL_PATH = payload.yolo_model_path

        if payload.confidence_threshold is not None:
            updates["confidence_threshold"] = str(payload.confidence_threshold)
            global_settings.MODEL_CONFIDENCE = float(payload.confidence_threshold)

        if payload.inference_interval is not None:
            updates["inference_interval"] = str(payload.inference_interval)

        if payload.max_reservation_duration is not None:
            updates["max_reservation_duration"] = str(payload.max_reservation_duration)

        if payload.parking_capacity is not None:
            updates["parking_capacity"] = "42"  # Always enforce calibrated 42 capacity

        if payload.reservation_timeout is not None:
            updates["reservation_timeout"] = str(payload.reservation_timeout)

        if payload.recommendation_strategy is not None:
            updates["recommendation_strategy"] = payload.recommendation_strategy

        if payload.reservation_enabled is not None:
            updates["reservation_enabled"] = "true" if payload.reservation_enabled else "false"

        if payload.system_theme is not None:
            updates["system_theme"] = payload.system_theme

        self.repo.update_settings(updates)
        return self.get_settings()

    def reset_to_defaults(self) -> SystemSettingOut:
        self.repo.reset_to_defaults()
        global_settings.MODEL_PATH = "Models/best_v1.pt"
        global_settings.MODEL_CONFIDENCE = 0.25
        return self.get_settings()
