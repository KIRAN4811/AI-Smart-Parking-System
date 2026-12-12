from pydantic_settings import BaseSettings, SettingsConfigDict
from typing import List, Set
import os


class Settings(BaseSettings):
    PROJECT_NAME: str = "AI Smart Parking System"
    VERSION: str = "1.0.0"
    ENVIRONMENT: str = "development"
    DEBUG: bool = True
    LOG_LEVEL: str = "INFO"

    API_V1_STR: str = "/api/v1"
    SECRET_KEY: str = "smart_parking_secure_secret_key_dev"
    ALGORITHM: str = "HS256"
    ACCESS_TOKEN_EXPIRE_MINUTES: int = 480

    # Database configuration (SQLite default)
    DATABASE_URL: str = "sqlite:///./smart_parking.db"

    # AI Model & Directory Paths
    MODEL_PATH: str = os.path.join("Models", "best.pt") if os.path.exists(os.path.join("Models", "best.pt")) else os.path.join("Models", "best_v1.pt")
    UPLOADS_DIR: str = "uploads"
    OUTPUTS_DIR: str = "outputs"
    ALLOWED_EXTENSIONS: Set[str] = {"jpg", "jpeg", "png"}
    MAX_UPLOAD_SIZE_MB: int = 10
    MODEL_CONFIDENCE: float = 0.25

    # Fixed Parking Map Configuration Path (Phase 3.3A)
    PARKING_MAP_CONFIG_PATH: str = os.path.join("backend", "app", "data", "parking_map_config.json")
    SLOT_COORDINATES_PATH: str = "slot_coordinates.json"

    # CORS Configuration
    CORS_ORIGINS: List[str] = [
        "http://localhost:8000",
        "http://127.0.0.1:8000",
        "http://localhost:3000",
    ]

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore"
    )


settings = Settings()
