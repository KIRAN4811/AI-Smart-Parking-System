# AI-Based Smart Parking Guidance & Reservation System

## Phase 0 – Project Setup & System Architecture

This repository contains the production-ready modular architecture for an **AI-Based Smart Parking Guidance & Reservation System**.

---

## 🌟 Technology Stack

- **Backend**: FastAPI (Python 3.10+)
- **Frontend**: HTML5, Vanilla CSS3, JavaScript
- **Database**: Managed Relational DB / SQLite / PostgreSQL (SQLAlchemy ORM)
- **AI Engine (Future Phase)**: YOLOv11 (`best.pt` model trained separately in Google Colab)

---

## 📂 Project Architecture & Directory Structure

```
AI_Smart_Parking_System/
├── backend/
│   ├── app/
│   │   ├── api/v1/          # REST API Controllers (Auth, Parking, Reservations, Reports, AI)
│   │   ├── models/          # SQLAlchemy Database ORM Models
│   │   ├── schemas/         # Pydantic Request/Response Validators
│   │   ├── services/        # Business Logic Interface Layer
│   │   ├── repositories/    # Data Access Layer
│   │   ├── config.py        # Environment Configuration
│   │   ├── database.py      # Database Engine & Session Factory
│   │   └── main.py          # FastAPI Application Entrypoint
│   └── tests/               # Unit & Integration Tests
├── frontend/
│   ├── static/              # CSS, JS, and Image Assets
│   └── templates/           # Public & Admin HTML5 Pages
├── docs/                    # Architecture Specs, ERD & API Documentation
├── requirements.txt         # Dependencies
├── .env.example             # Config Template
└── README.md
```

---

## 🚀 Getting Started (Phase 0 Setup)

### 1. Environment Setup
```bash
python -m venv venv
# On Windows:
venv\Scripts\activate
# On Linux/macOS:
source venv/bin/activate
```

### 2. Install Dependencies
```bash
pip install -r requirements.txt
```

### 3. Running the Server
```bash
uvicorn backend.app.main:app --reload --port 8000
```

- **Interactive API Documentation (Swagger)**: `http://127.0.0.1:8000/docs`
- **ReDoc API Documentation**: `http://127.0.0.1:8000/redoc`
- **Public Home Page**: `http://127.0.0.1:8000/`
- **Driver Parking Map**: `http://127.0.0.1:8000/driver/parking`
- **Admin Portal**: `http://127.0.0.1:8000/admin/login`

---

## 📋 Features & Roadmap

- [x] **Phase 0**: Project setup, clean architecture, database schema design, API planning, and UI route structure.
- [ ] **Phase 1**: Core Database & API Business Logic Implementation.
- [ ] **Phase 2**: Driver & Admin Frontend Visual Interface Development.
- [ ] **Phase 3**: Google Colab YOLOv11 AI Model Integration (`best.pt`).
- [ ] **Phase 4**: Real-time CCTV Stream & Live WebSocket Status Updates.
