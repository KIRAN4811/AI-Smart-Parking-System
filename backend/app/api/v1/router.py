from fastapi import APIRouter
from backend.app.api.v1 import auth, parking, reservations, reports, ai, predict, parking_map, settings
from backend.app.api.health import router as health_router

api_v1_router = APIRouter()

api_v1_router.include_router(health_router)
api_v1_router.include_router(predict.router)
api_v1_router.include_router(parking_map.router)
api_v1_router.include_router(auth.router)
api_v1_router.include_router(parking.router)
api_v1_router.include_router(reservations.router)
api_v1_router.include_router(reports.router)
api_v1_router.include_router(settings.router)
api_v1_router.include_router(ai.router)
