from typing import Dict, Optional, List
from sqlalchemy.orm import Session
from datetime import datetime
from backend.app.models.setting import SystemSetting


DEFAULT_SETTINGS = {
    "yolo_model_path": ("Models/best_v1.pt", "Path to YOLO object detection model file"),
    "confidence_threshold": ("0.25", "Minimum confidence threshold for vehicle detection"),
    "inference_interval": ("5", "Inference loop execution interval in seconds"),
    "max_reservation_duration": ("120", "Maximum allowed parking slot reservation duration in minutes"),
    "parking_capacity": ("42", "Total parking slot capacity of the facility"),
    "reservation_timeout": ("15", "Reservation expiration timeout window in minutes"),
    "recommendation_strategy": ("nearest", "Recommendation algorithm strategy: nearest, available_first, zone_a"),
    "reservation_enabled": ("true", "Master switch enabling/disabling driver parking reservations"),
    "system_theme": ("dark", "System interface theme setting (dark/light)"),
    "current_session_id": ("default_session", "Current active parking detection session ID")
}


class SettingRepository:
    """Data Access Repository for System Settings."""

    def __init__(self, db: Session):
        self.db = db

    def seed_defaults_if_empty(self) -> None:
        existing_keys = {s.key for s in self.db.query(SystemSetting).all()}
        added = False
        for key, (val, desc) in DEFAULT_SETTINGS.items():
            if key not in existing_keys:
                setting = SystemSetting(
                    key=key,
                    value=val,
                    description=desc,
                    updated_at=datetime.utcnow()
                )
                self.db.add(setting)
                added = True
        if added:
            self.db.commit()

    def get_all_as_dict(self) -> Dict[str, str]:
        self.seed_defaults_if_empty()
        settings = self.db.query(SystemSetting).all()
        return {s.key: s.value for s in settings}

    def get_last_updated(self) -> Optional[str]:
        latest = self.db.query(SystemSetting).order_by(SystemSetting.updated_at.desc()).first()
        if latest and latest.updated_at:
            return latest.updated_at.strftime("%Y-%m-%d %H:%M:%S")
        return None

    def update_settings(self, updates: Dict[str, str]) -> Dict[str, str]:
        self.seed_defaults_if_empty()
        now = datetime.utcnow()
        for key, val in updates.items():
            if val is None:
                continue
            str_val = str(val).lower() if isinstance(val, bool) else str(val)
            setting = self.db.query(SystemSetting).filter(SystemSetting.key == key).first()
            if setting:
                setting.value = str_val
                setting.updated_at = now
            else:
                setting = SystemSetting(
                    key=key,
                    value=str_val,
                    description=f"Configuration for {key}",
                    updated_at=now
                )
                self.db.add(setting)
        self.db.commit()
        return self.get_all_as_dict()

    def reset_to_defaults(self) -> Dict[str, str]:
        now = datetime.utcnow()
        for key, (val, desc) in DEFAULT_SETTINGS.items():
            setting = self.db.query(SystemSetting).filter(SystemSetting.key == key).first()
            if setting:
                setting.value = val
                setting.updated_at = now
            else:
                setting = SystemSetting(key=key, value=val, description=desc, updated_at=now)
                self.db.add(setting)
        self.db.commit()
        return self.get_all_as_dict()
