from backend.app.schemas.auth import Token, TokenData, AdminLogin, AdminOut
from backend.app.schemas.parking import (
    ParkingSlotBase, ParkingSlotCreate, ParkingSlotUpdate, ParkingSlotOut,
    ParkingAreaBase, ParkingAreaCreate, ParkingAreaOut, SyncParkingStatusRequest
)
from backend.app.schemas.reservation import (
    ReservationCreate, ReservationOut, ReservationCancelResponse, ReservationStatusUpdate, ReservationStatusEnum
)
from backend.app.schemas.report import ReportOut, ParkingStatsOut, AnalyticsDataOut
from backend.app.schemas.ai import AIDetectionResponse, SlotDetectionResult
from backend.app.schemas.setting import SystemSettingOut, SystemSettingUpdate

__all__ = [
    "Token", "TokenData", "AdminLogin", "AdminOut",
    "ParkingSlotBase", "ParkingSlotCreate", "ParkingSlotUpdate", "ParkingSlotOut",
    "ParkingAreaBase", "ParkingAreaCreate", "ParkingAreaOut", "SyncParkingStatusRequest",
    "ReservationCreate", "ReservationOut", "ReservationCancelResponse", "ReservationStatusUpdate", "ReservationStatusEnum",
    "ReportOut", "ParkingStatsOut", "AnalyticsDataOut",
    "AIDetectionResponse", "SlotDetectionResult",
    "SystemSettingOut", "SystemSettingUpdate"
]
