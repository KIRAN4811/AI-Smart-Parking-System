from pydantic import BaseModel
from datetime import datetime
from typing import List, Dict, Any, Optional


class ReportOut(BaseModel):
    id: int
    parking_area_id: int
    available_slots: int
    occupied_slots: int
    occupancy_percentage: float
    generated_at: datetime

    class Config:
        from_attributes = True


class ParkingStatsOut(BaseModel):
    total_areas: int
    total_slots: int
    available_slots: int
    occupied_slots: int
    reserved_slots: int
    active_reservations: Optional[int] = 0
    total_reservations: int
    completed_reservations: int
    cancelled_reservations: int
    overall_occupancy_percentage: float


class HourlyOccupancyItem(BaseModel):
    hour: str
    occupancy_count: int
    percentage: float


class TrendDataPoint(BaseModel):
    label: str
    occupied: int
    available: int
    reservations: int


class PeriodStatRow(BaseModel):
    period: str
    total_slots: int
    avg_occupied: float
    avg_available: float
    total_reservations: int
    occupancy_rate: str


class AnalyticsDataOut(BaseModel):
    period: str  # daily, weekly, monthly
    trend_labels: List[str]
    occupied_trend: List[int]
    available_trend: List[int]
    reservation_trend: List[int]
    peak_hours: List[HourlyOccupancyItem]
    period_stats: List[PeriodStatRow]
    slot_usage: Optional[List[Dict[str, Any]]] = []
    status_distribution: Optional[Dict[str, int]] = {}
    reservation_distribution: Optional[Dict[str, int]] = {}
    has_historical_data: Optional[bool] = True
