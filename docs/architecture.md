# Architecture Specification - AI Smart Parking System (Refined)

## Executive Overview
The AI-Based Smart Parking Guidance & Reservation System is built using a **Clean Modular Architecture** pattern.
It cleanly isolates UI templates, API routing controllers, core business domain services, database repositories, and AI inference engines.

---

## Architectural Rules & Refinements (Version 1)

1. **Parking Slot Status (Version 1 UI)**:
   - The user interface displays **only two parking states**:
     - `AVAILABLE` (Blue color code: `#2563eb` / `#60a5fa`)
     - `OCCUPIED` (Red color code: `#ef4444`)
   - `RESERVED` and `MAINTENANCE` are preserved in the backend/database schema as internal statuses for future expansion, but do **NOT** appear in the Version 1 UI map.

2. **Reservation System Decoupling**:
   - A driver slot reservation does **NOT** immediately change the parking slot color or visual state on the live parking map.
   - Reservations are managed independently through the `reservations` database table.
   - Double booking is prevented in the backend API using reservation validation checks rather than mutating parking slot colors.

3. **AI Detection API Pipeline (`POST /api/v1/ai/detect`)**:
   - Ingests a parking lot frame image.
   - Runs the YOLOv11 model (`best.pt`).
   - Detects vehicle occupancy for each parking slot.
   - Updates parking slot records in the database.
   - Returns:
     - `total_slots` (integer)
     - `available_slots` (integer)
     - `occupied_slots` (integer)
     - `occupancy_percentage` (float)
     - `slot_by_slot_status` (array of detected slots with ID, number, status, confidence, and bounding box coordinates)

---

## Architectural Layers

1. **Presentation Layer (Frontend)**:
   - Built with semantic HTML5, Vanilla CSS3, and ES6 JavaScript.
   - Renders 2-state slot statuses (AVAILABLE = Blue, OCCUPIED = Red).

2. **API & Gateway Layer (FastAPI)**:
   - High-performance Python async framework.
   - Pydantic schemas enforce incoming request payload validation and outgoing response contracts.

3. **Domain & Business Logic Layer (Services)**:
   - Decoupled service classes (`ParkingService`, `ReservationService`, `ReportService`, `AuthService`, `AIService`).

4. **Data Access & Storage Layer (Repositories & ORM)**:
   - Repository pattern abstraction shielding database operations from domain services.
   - SQLAlchemy 2.0 ORM managing normalized relational entities (`Admin`, `ParkingArea`, `ParkingSlot`, `Reservation`, `Report`).

5. **AI Subsystem (Future YOLOv11 Engine)**:
   - Isolated `AIService` placeholder designed to accept frame images, invoke `best.pt`, update slot records, and return complete detection statistics.
