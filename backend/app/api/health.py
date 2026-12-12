from fastapi import APIRouter
from pydantic import BaseModel
from backend.app.config import settings

router = APIRouter(tags=["Health Check"])


class HealthCheckResponse(BaseModel):
    status: str
    service: str
    version: str


@router.get(
    "/health",
    response_model=HealthCheckResponse,
    summary="Application Health Check",
    description="Check if backend service is running healthy."
)
async def health_check():
    return HealthCheckResponse(
        status="healthy",
        service=settings.PROJECT_NAME,
        version=settings.VERSION
    )
