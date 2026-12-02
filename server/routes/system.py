"""System health and operational status endpoints."""

from datetime import datetime
from fastapi import APIRouter
from server.hardware_manager import manager
from server.schemas import HealthResponse, SystemStatusResponse

router = APIRouter(prefix="/system", tags=["System"])


@router.get(
    "/health",
    response_model=HealthResponse,
    summary="Health check",
    description="Returns basic liveness status and server timestamp.",
)
async def get_health() -> HealthResponse:
    return HealthResponse(
        status="healthy",
        timestamp=datetime.now().isoformat(),
        version="1.0.0",
    )


@router.get(
    "/status",
    response_model=SystemStatusResponse,
    summary="System and telemetry status",
    description="Returns detailed operating mode (hardware, simulation, or disconnected) and telemetry notices.",
)
async def get_status() -> SystemStatusResponse:
    return await manager.get_status()
