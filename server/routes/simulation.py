"""Software simulation mode initialization endpoints."""

from fastapi import APIRouter, HTTPException, status
from server.hardware_manager import manager
from server.schemas import InitSimulationRequest, InitSimulationResponse

router = APIRouter(prefix="/simulation", tags=["Simulation"])


@router.post(
    "/init",
    response_model=InitSimulationResponse,
    summary="Initialize simulation mode",
    description=(
        "Activates safe software simulation mode using SoftwareModelClient. "
        "Does not require or access any physical hardware or serial ports. "
        "All telemetry produced in this mode is explicitly flagged as simulated."
    ),
)
async def init_simulation(req: InitSimulationRequest = InitSimulationRequest()) -> InitSimulationResponse:
    try:
        return await manager.init_simulation(predictor=req.predictor)
    except RuntimeError as exc:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail=str(exc),
        ) from exc
    except Exception as exc:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to initialize simulation mode: {exc}",
        ) from exc
