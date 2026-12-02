"""FastAPI Application for BranchLab Web Interface."""

from contextlib import asynccontextmanager
from fastapi import FastAPI, HTTPException, Request, status
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse

from server.hardware_manager import manager
from server.routes.benchmark import router as benchmark_router
from server.routes.hardware import router as hardware_router
from server.routes.simulation import router as simulation_router
from server.routes.system import router as system_router
from server.routes.workloads import router as workloads_router
from server.routes.ws_experiment import router as ws_router
from server.schemas import ErrorResponse


@asynccontextmanager
async def lifespan(app: FastAPI):
    """Lifecycle manager for the FastAPI server."""
    # Startup
    yield
    # Shutdown: safely close any open hardware or simulation sessions
    await manager.disconnect()


app = FastAPI(
    title="BranchLab Engineering API Bridge",
    description=(
        "Unified HTTP and WebSocket bridge providing programmatic access to the BranchLab "
        "hardware-in-the-loop branch prediction benchmark system. Connects modern web frontends "
        "to physical Arduino Uno hardware (Option A 5-LED display & 3-bit IC FSM) and "
        "software simulation models without modifying underlying predictor logic."
    ),
    version="1.0.0",
    docs_url="/docs",
    redoc_url="/redoc",
    openapi_url="/openapi.json",
    lifespan=lifespan,
)

# CORS configuration restricted to local development origins
app.add_middleware(
    CORSMiddleware,
    allow_origins=[
        "http://localhost:5173",
        "http://127.0.0.1:5173",
        "http://localhost:3000",
        "http://127.0.0.1:3000",
    ],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Global custom exception handler for standard Python errors
@app.exception_handler(ValueError)
async def value_error_handler(request: Request, exc: ValueError):
    return JSONResponse(
        status_code=status.HTTP_400_BAD_REQUEST,
        content=ErrorResponse(
            error="INVALID_ARGUMENT",
            message=str(exc),
        ).model_dump(),
    )


@app.exception_handler(RuntimeError)
async def runtime_error_handler(request: Request, exc: RuntimeError):
    return JSONResponse(
        status_code=status.HTTP_409_CONFLICT,
        content=ErrorResponse(
            error="OPERATION_CONFLICT",
            message=str(exc),
        ).model_dump(),
    )


@app.exception_handler(TimeoutError)
async def timeout_error_handler(request: Request, exc: TimeoutError):
    return JSONResponse(
        status_code=status.HTTP_504_GATEWAY_TIMEOUT,
        content=ErrorResponse(
            error="HARDWARE_TIMEOUT",
            message=str(exc),
        ).model_dump(),
    )


# Mount routers under /api
app.include_router(system_router, prefix="/api")
app.include_router(hardware_router, prefix="/api")
app.include_router(simulation_router, prefix="/api")
app.include_router(workloads_router, prefix="/api")
app.include_router(benchmark_router, prefix="/api")

# Mount WebSocket router
app.include_router(ws_router)


@app.get("/", tags=["Root"], summary="API Root")
async def root():
    return {
        "project": "BranchLab Hardware-in-the-Loop Branch Predictor",
        "service": "FastAPI Backend Bridge",
        "version": "1.0.0",
        "docs": "/docs",
        "redoc": "/redoc",
        "api_prefix": "/api",
    }
