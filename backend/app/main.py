from fastapi import FastAPI, Request
from fastapi.staticfiles import StaticFiles
from fastapi.templating import Jinja2Templates
from fastapi.middleware.cors import CORSMiddleware
from fastapi.exceptions import RequestValidationError
from starlette.exceptions import HTTPException as StarletteHTTPException
from contextlib import asynccontextmanager
import os
import logging

from backend.app.config import settings
from backend.app.database import engine, Base, SessionLocal, migrate_sqlite_columns
from backend.app.core.logging_config import setup_logging
from backend.app.core.exceptions import (
    http_exception_handler,
    validation_exception_handler,
    generic_exception_handler
)
from backend.app.services.ai_service import YOLOModelManager
from backend.app.services.parking_map_service import ParkingMapManager
from backend.app.services.seed_service import seed_parking_database
from backend.app.api.health import router as health_router
from backend.app.api.v1.router import api_v1_router
from backend.app.api.parking_map import router as parking_slots_router
from backend.app.api.zones import router as zones_router

# Setup application logging
logger = setup_logging()


@asynccontextmanager
async def lifespan(app: FastAPI):
    """
    Lifespan event handler for startup and shutdown operations.
    Initializes DB tables, runs seed script for 50 parking slots, and loads YOLOv11 & Parking Map Config.
    """
    logger.info(f"Starting {settings.PROJECT_NAME} v{settings.VERSION} [{settings.ENVIRONMENT}]")

    # 1. Initialize Database Tables & Migrations
    try:
        Base.metadata.create_all(bind=engine)
        migrate_sqlite_columns()
        logger.info("Database schemas & column migrations initialized.")
    except Exception as exc:
        logger.error(f"Failed to initialize database tables: {exc}")

    # 2. Seed 50 Parking Slots into Database
    try:
        db = SessionLocal()
        seed_parking_database(db)
        db.close()
    except Exception as exc:
        logger.error(f"Failed to seed database slots: {exc}")

    # 3. Ensure Upload & Output directories exist
    os.makedirs(settings.UPLOADS_DIR, exist_ok=True)
    os.makedirs(settings.OUTPUTS_DIR, exist_ok=True)

    # 4. Load YOLO Model ONCE on application startup
    try:
        model_manager = YOLOModelManager.get_instance()
        model_manager.load_model(settings.MODEL_PATH)
        logger.info("YOLOv11 Model loaded and ready for inference requests.")
    except Exception as exc:
        logger.error(f"CRITICAL: Failed to load YOLO Model on startup: {exc}")

    # 5. Load Fixed Parking Map Configuration ONCE on startup
    try:
        map_manager = ParkingMapManager.get_instance()
        map_manager.load_config(settings.PARKING_MAP_CONFIG_PATH)
        logger.info("Fixed Parking Map configuration loaded successfully.")
    except Exception as exc:
        logger.error(f"Failed to load fixed parking map configuration: {exc}")

    yield

    logger.info(f"Shutting down {settings.PROJECT_NAME} backend service.")


app = FastAPI(
    title=settings.PROJECT_NAME,
    version=settings.VERSION,
    openapi_url=f"{settings.API_V1_STR}/openapi.json",
    docs_url="/docs",
    redoc_url="/redoc",
    description="Production-ready FastAPI backend architecture for AI-Based Smart Parking Guidance & Reservation System.",
    lifespan=lifespan
)

# ---------------------------------------------------------
# CORS Middleware Configuration
# ---------------------------------------------------------
app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.CORS_ORIGINS,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# ---------------------------------------------------------
# Exception Handlers Registration
# ---------------------------------------------------------
app.add_exception_handler(StarletteHTTPException, http_exception_handler)
app.add_exception_handler(RequestValidationError, validation_exception_handler)
app.add_exception_handler(Exception, generic_exception_handler)

# ---------------------------------------------------------
# Static File & Template Mounts
# ---------------------------------------------------------
static_dir = os.path.join(os.path.dirname(__file__), "..", "..", "frontend", "static")
templates_dir = os.path.join(os.path.dirname(__file__), "..", "..", "frontend", "templates")

if os.path.exists(static_dir):
    app.mount("/static", StaticFiles(directory=static_dir), name="static")

app.mount("/uploads", StaticFiles(directory=settings.UPLOADS_DIR), name="uploads")
app.mount("/outputs", StaticFiles(directory=settings.OUTPUTS_DIR), name="outputs")

templates = Jinja2Templates(directory=templates_dir)

# ---------------------------------------------------------
# Frontend Page Template Routes
# ---------------------------------------------------------
@app.get("/", summary="Home Page")
async def home_page(request: Request):
    return templates.TemplateResponse(request=request, name="index.html")


@app.get("/upload", summary="Upload Parking Image Page")
async def upload_page(request: Request):
    return templates.TemplateResponse(request=request, name="upload.html")


@app.get("/results", summary="Detection Results Page")
async def results_page(request: Request):
    return templates.TemplateResponse(request=request, name="results.html")


@app.get("/parking-map", summary="Parking Map Page")
async def parking_map_page(request: Request):
    return templates.TemplateResponse(request=request, name="parking_map.html")


@app.get("/about", summary="About & MVGR College Details")
async def about_page(request: Request):
    return templates.TemplateResponse(request=request, name="about.html")


@app.get("/admin/login", summary="Admin Login Page")
async def admin_login_page(request: Request):
    return templates.TemplateResponse(request=request, name="admin_login.html")


@app.get("/admin/dashboard", summary="Admin Dashboard Overview")
async def admin_dashboard_page(request: Request):
    return templates.TemplateResponse(request=request, name="admin_dashboard.html")


@app.get("/admin/parking-management", summary="Admin Parking Management")
async def admin_parking_mgmt_page(request: Request):
    return templates.TemplateResponse(request=request, name="admin_parking_mgmt.html")


@app.get("/admin/reservations", summary="Admin Reservations Overview")
async def admin_reservations_page(request: Request):
    return templates.TemplateResponse(request=request, name="admin_reservations.html")


@app.get("/admin/reports", summary="Admin Reports & Analytics")
async def admin_reports_page(request: Request):
    return templates.TemplateResponse(request=request, name="admin_reports.html")


@app.get("/admin/settings", summary="Admin System Settings")
async def admin_settings_page(request: Request):
    return templates.TemplateResponse(request=request, name="admin_settings.html")

# API Routers Mounting
# ---------------------------------------------------------
# Mount Root Health Check Route GET /health
app.include_router(health_router)

# Mount Root Parking Slots Router (/api/parking-slots, /api/parking-summary)
app.include_router(parking_slots_router, prefix="/api")

# Mount Multi-Zone Router (/api/zones)
app.include_router(zones_router)

# Mount API V1 Routers (/api/v1/...)
app.include_router(api_v1_router, prefix=settings.API_V1_STR)
