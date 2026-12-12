import csv
import io
import json
from datetime import datetime
from typing import Dict, Any
from sqlalchemy.orm import Session

from backend.app.repositories.report_repo import ReportRepository
from backend.app.repositories.reservation_repo import ReservationRepository


class ReportService:
    """Report and analytics business logic service."""

    def __init__(self, db: Session):
        self.db = db
        self.report_repo = ReportRepository(db)
        self.reservation_repo = ReservationRepository(db)

    def get_summary_statistics(self) -> Dict[str, Any]:
        return self.report_repo.get_overall_stats()

    def get_analytics_data(self, period: str = "daily") -> Dict[str, Any]:
        return self.report_repo.get_analytics(period=period)

    def export_reports(self, format_type: str = "csv") -> Dict[str, Any]:
        reservations = self.reservation_repo.get_all()
        now_str = datetime.utcnow().strftime("%Y-%m-%d %H:%M:%S")

        export_rows = []
        for r in reservations:
            slot_num = r.parking_slot.slot_number if r.parking_slot else f"Slot #{r.parking_slot_id}"
            export_rows.append({
                "Reservation ID": r.reservation_id,
                "Driver Name": r.driver_name or "Guest Driver",
                "Vehicle Number": r.vehicle_number or "N/A",
                "Parking Slot": slot_num,
                "Status": r.status,
                "Booking Time": r.created_at.strftime("%Y-%m-%d %H:%M:%S") if r.created_at else "N/A",
                "Arrival Time": r.arrival_time.strftime("%Y-%m-%d %H:%M:%S") if r.arrival_time else "N/A",
                "Exit Time": r.exit_time.strftime("%Y-%m-%d %H:%M:%S") if r.exit_time else "N/A"
            })

        if format_type.lower() == "json":
            content = json.dumps({
                "system": "SmartPark AI System Analytics Export",
                "generated_at": now_str,
                "total_records": len(export_rows),
                "data": export_rows
            }, indent=2)
            media_type = "application/json"
            filename = f"parking_report_{datetime.utcnow().strftime('%Y%m%d_%H%M%S')}.json"
        else:
            # CSV export
            output = io.StringIO()
            fieldnames = ["Reservation ID", "Driver Name", "Vehicle Number", "Parking Slot", "Status", "Booking Time", "Arrival Time", "Exit Time"]
            writer = csv.DictWriter(output, fieldnames=fieldnames)
            writer.writeheader()
            for row in export_rows:
                writer.writerow(row)
            content = output.getvalue()
            media_type = "text/csv"
            filename = f"parking_report_{datetime.utcnow().strftime('%Y%m%d_%H%M%S')}.csv"

        return {
            "content": content,
            "media_type": media_type,
            "filename": filename
        }
