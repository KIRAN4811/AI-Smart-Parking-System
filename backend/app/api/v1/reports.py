from fastapi import APIRouter, Depends, Query, Response
from sqlalchemy.orm import Session

from backend.app.database import get_db
from backend.app.schemas.report import ParkingStatsOut, AnalyticsDataOut
from backend.app.services.report_service import ReportService

router = APIRouter(prefix="/reports", tags=["Reports & Analytics"])


@router.get("/stats", response_model=ParkingStatsOut, summary="Get Parking Statistics")
async def get_parking_stats(db: Session = Depends(get_db)):
    """
    Retrieve real-time occupancy statistics and metrics.
    """
    service = ReportService(db)
    return service.get_summary_statistics()


@router.get("/analytics", response_model=AnalyticsDataOut, summary="Get Analytics Chart Data")
async def get_analytics_data(
    period: str = Query("daily", description="Aggregation period: daily, weekly, or monthly"),
    db: Session = Depends(get_db)
):
    """
    Retrieve occupancy trends, peak hours, and period summary statistics for Chart.js dashboard.
    """
    service = ReportService(db)
    return service.get_analytics_data(period=period)


@router.get("/export", summary="Export Parking Reports")
async def export_reports(
    format: str = Query("csv", description="File format: csv or json"),
    db: Session = Depends(get_db)
):
    """
    Export historical parking utilization and reservation data in CSV or JSON format.
    """
    service = ReportService(db)
    result = service.export_reports(format_type=format)
    return Response(
        content=result["content"],
        media_type=result["media_type"],
        headers={
            "Content-Disposition": f'attachment; filename="{result["filename"]}"'
        }
    )
