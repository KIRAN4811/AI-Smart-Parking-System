# REST API Endpoint Specifications (v1 - Refined)

Base URL: `/api/v1`

| Endpoint | Method | Access | Description |
|---|---|---|---|
| `/auth/login` | POST | Public | Authenticate admin credentials & retrieve JWT token |
| `/auth/logout` | POST | Admin | Logout admin session |
| `/parking/status` | GET | Public | Fetch real-time slot statuses and coordinates (V1 statuses: AVAILABLE, OCCUPIED) |
| `/parking/image` | POST | Admin | Upload parking area reference frame image |
| `/parking/sync` | POST | Admin | Synchronize manual or detected slot statuses |
| `/reservations` | POST | Public | Reserve an available slot (validates availability to prevent double booking; does not mutate map color) |
| `/reservations/{id}/cancel` | POST | Driver/Admin | Cancel an active slot reservation |
| `/reservations/{id}` | GET | Public | Get reservation details by reservation code |
| `/reservations` | GET | Admin | List all active/historical reservations |
| `/reports/stats` | GET | Admin | Fetch live occupancy statistics and metric summaries |
| `/reports/export` | GET | Admin | Export historical occupancy analytics |
| `/ai/detect` | POST | Admin | Submit parking frame image to YOLOv11 model (`best.pt`), update slot DB records, and return metrics & slot-by-slot statuses |

---

## Detailed AI Detection Contract (`POST /api/v1/ai/detect`)

- **Content-Type**: `multipart/form-data`
- **Body**: `file` (Binary image upload)
- **Response Payload Structure**:
  ```json
  {
    "total_slots": 50,
    "available_slots": 32,
    "occupied_slots": 18,
    "occupancy_percentage": 36.0,
    "slot_by_slot_status": [
      {
        "slot_id": 1,
        "slot_number": "A-101",
        "status": "AVAILABLE",
        "confidence": 0.95,
        "bbox": {
          "x_min": 10.5,
          "y_min": 20.0,
          "x_max": 80.0,
          "y_max": 120.0
        }
      },
      {
        "slot_id": 2,
        "slot_number": "A-102",
        "status": "OCCUPIED",
        "confidence": 0.98,
        "bbox": {
          "x_min": 90.0,
          "y_min": 20.0,
          "x_max": 160.0,
          "y_max": 120.0
        }
      }
    ]
  }
  ```
