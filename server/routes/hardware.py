"""Hardware communication and serial connection endpoints."""

from fastapi import APIRouter, HTTPException, status
from server.hardware_manager import manager
from server.schemas import (
    ConnectHardwareRequest,
    ConnectHardwareResponse,
    DisconnectResponse,
    PortsResponse,
)

router = APIRouter(prefix="/hardware", tags=["Hardware"])


@router.get(
    "/ports",
    response_model=PortsResponse,
    summary="Discover serial ports",
    description="Lists all USB-serial ports available on the host machine without opening them.",
)
async def list_ports() -> PortsResponse:
    try:
        ports = await manager.list_ports()
        return PortsResponse(ports=ports, count=len(ports))
    except Exception as exc:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to scan serial ports: {exc}",
        ) from exc


@router.post(
    "/connect",
    response_model=ConnectHardwareResponse,
    summary="Connect to physical Arduino",
    description="Establishes a serial connection to the Arduino Uno, sends PING, and verifies communication.",
)
async def connect_hardware(req: ConnectHardwareRequest) -> ConnectHardwareResponse:
    try:
        return await manager.connect_hardware(
            port=req.port, baudrate=req.baudrate, timeout=req.timeout
        )
    except RuntimeError as exc:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=str(exc),
        ) from exc
    except Exception as exc:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Hardware connection failed: {exc}",
        ) from exc


@router.post(
    "/disconnect",
    response_model=DisconnectResponse,
    summary="Disconnect active session",
    description="Safely closes the active serial port connection or simulation session.",
)
async def disconnect() -> DisconnectResponse:
    try:
        return await manager.disconnect()
    except RuntimeError as exc:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail=str(exc),
        ) from exc
    except Exception as exc:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Disconnect failed: {exc}",
        ) from exc
