# Database Schema Specification (Refined)

## Entity Relational Diagram

```mermaid
erDiagram
    ADMINS ||--o{ PARKING_AREAS : "owns"
    PARKING_AREAS ||--o{ PARKING_SLOTS : "contains"
    PARKING_SLOTS ||--o{ RESERVATIONS : "has"
    PARKING_AREAS ||--o{ REPORTS : "generates"
```

## Schema Definitions

### 1. `admins`
- `id` (INTEGER, PK, AUTOINCREMENT)
- `username` (VARCHAR(50), UNIQUE, NOT NULL, INDEX)
- `password_hash` (VARCHAR(255), NOT NULL)
- `full_name` (VARCHAR(100), NOT NULL)
- `email` (VARCHAR(120), UNIQUE, NOT NULL, INDEX)
- `created_at` (DATETIME, DEFAULT CURRENT_TIMESTAMP)

### 2. `parking_areas`
- `id` (INTEGER, PK, AUTOINCREMENT)
- `admin_id` (INTEGER, FK -> admins.id, NOT NULL)
- `name` (VARCHAR(100), NOT NULL)
- `location` (VARCHAR(255), NOT NULL)
- `total_slots` (INTEGER, DEFAULT 0)
- `created_at` (DATETIME, DEFAULT CURRENT_TIMESTAMP)

### 3. `parking_slots`
- `id` (INTEGER, PK, AUTOINCREMENT)
- `parking_area_id` (INTEGER, FK -> parking_areas.id, NOT NULL, INDEX)
- `slot_number` (VARCHAR(20), NOT NULL)
- `status` (VARCHAR(20), DEFAULT 'AVAILABLE')
  - *Version 1 UI States*: `AVAILABLE` (Blue), `OCCUPIED` (Red)
  - *Internal DB Reserved Values*: `RESERVED`, `MAINTENANCE` (kept for future expansion, hidden from V1 UI)
- `coordinates` (TEXT / JSON)
- `created_at` (DATETIME, DEFAULT CURRENT_TIMESTAMP)
- *Constraint*: UNIQUE (`parking_area_id`, `slot_number`)

### 4. `reservations`
- `id` (INTEGER, PK, AUTOINCREMENT)
- `reservation_id` (VARCHAR(36), UNIQUE, NOT NULL, INDEX)
- `parking_slot_id` (INTEGER, FK -> parking_slots.id, NOT NULL, INDEX)
- `driver_name` (VARCHAR(100), NULLABLE)
- `start_time` (DATETIME, NOT NULL)
- `expiry_time` (DATETIME, NOT NULL)
- `status` (VARCHAR(20), DEFAULT 'ACTIVE') -- PENDING, ACTIVE, COMPLETED, CANCELLED, EXPIRED
- `created_at` (DATETIME, DEFAULT CURRENT_TIMESTAMP)
- *Note*: Reservations do NOT alter slot map color. Double booking is prevented via reservation validation logic in the reservation module.

### 5. `reports`
- `id` (INTEGER, PK, AUTOINCREMENT)
- `parking_area_id` (INTEGER, FK -> parking_areas.id, NOT NULL, INDEX)
- `available_slots` (INTEGER, NOT NULL)
- `occupied_slots` (INTEGER, NOT NULL)
- `occupancy_percentage` (FLOAT, NOT NULL)
- `generated_at` (DATETIME, DEFAULT CURRENT_TIMESTAMP, INDEX)
