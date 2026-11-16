"""Pydantic request and response schemas for BranchLab API."""

from enum import Enum
from typing import Any, Dict, List, Optional
from pydantic import BaseModel, Field


class OperatingMode(str, Enum):
    """The operating mode of the BranchLab backend."""
    DISCONNECTED = "disconnected"
    SIMULATION = "simulation"
    HARDWARE = "hardware"


class HealthResponse(BaseModel):
    """Basic health check response."""
    status: str = Field(..., examples=["healthy"])
    timestamp: str = Field(..., description="ISO 8601 server timestamp")
    version: str = Field(default="1.0.0")


class SystemStatusResponse(BaseModel):
    """Detailed operational status of the BranchLab backend."""
    mode: OperatingMode = Field(..., description="Current operating mode")
    is_simulated: bool = Field(
        ...,
        description="Explicit flag: True for software simulation, False for physical hardware",
    )
    is_busy: bool = Field(
        ...,
        description="Whether an experiment or hardware operation is currently in progress",
    )
    port: Optional[str] = Field(
        None,
        description="Connected serial port name if in hardware mode, None otherwise",
    )
    baudrate: Optional[int] = Field(
        None,
        description="Baud rate (9600 for Arduino Uno) if in hardware mode",
    )
    connected_at: Optional[str] = Field(
        None,
        description="Timestamp when the current session was established",
    )
    last_ping: Optional[str] = Field(
        None,
        description="Last verified handshake response from device or software model",
    )
    telemetry_notice: str = Field(
        ...,
        description="Human-readable verification status of all readings",
    )


class SerialPortInfo(BaseModel):
    """Information about a discovered USB/Serial port."""
    device: str = Field(..., examples=["/dev/cu.usbmodem14101", "COM3"])
    description: str = Field(..., examples=["Arduino Uno"])


class PortsResponse(BaseModel):
    """Response containing discovered serial ports."""
    ports: List[SerialPortInfo] = Field(default_factory=list)
    count: int = Field(..., description="Number of detected ports")


class ConnectHardwareRequest(BaseModel):
    """Request to connect to a physical Arduino via USB serial."""
    port: str = Field(..., description="Serial port identifier (e.g. COM3 or /dev/cu.usbmodem*)")
    baudrate: int = Field(default=9600, description="Serial baudrate (BranchLab standard is 9600)")
    timeout: float = Field(default=2.0, ge=0.5, le=10.0, description="Serial timeout in seconds")


class ConnectHardwareResponse(BaseModel):
    """Response returned upon connecting to hardware."""
    success: bool
    mode: OperatingMode = OperatingMode.HARDWARE
    is_simulated: bool = False
    port: str
    baudrate: int
    ping_response: str
    message: str


class InitSimulationRequest(BaseModel):
    """Optional configuration for initializing software simulation mode."""
    predictor: str = Field(default="three_bit_fsm", description="Initial predictor to reset model to")


class InitSimulationResponse(BaseModel):
    """Response returned upon initializing software simulation mode."""
    success: bool
    mode: OperatingMode = OperatingMode.SIMULATION
    is_simulated: bool = True
    ping_response: str
    message: str
    telemetry_notice: str = "SIMULATION ONLY: Values are produced by Python reference models, not physical hardware."


class DisconnectResponse(BaseModel):
    """Response returned upon closing a hardware or simulation session."""
    success: bool
    mode: OperatingMode = OperatingMode.DISCONNECTED
    message: str


class WorkloadInfo(BaseModel):
    """Metadata describing an available branch workload."""
    id: str = Field(..., examples=["loop"])
    name: str = Field(..., examples=["Loop"])
    description: str = Field(..., examples=["Loop branch: 7 Taken then 1 Not Taken, repeated."])
    default_length: int = Field(default=20)


class WorkloadListResponse(BaseModel):
    """Response containing all available branch workloads."""
    workloads: List[WorkloadInfo]
    count: int


class WorkloadPreviewRequest(BaseModel):
    """Request to preview an actual branch sequence trace."""
    workload_id: str = Field(..., examples=["alternating"])
    length: int = Field(default=20, ge=1, le=1000)
    seed: int = Field(default=12345, description="Random seed if workload uses randomness")


class WorkloadPreviewResponse(BaseModel):
    """Response containing the generated branch trace."""
    workload_id: str
    length: int
    trace: List[int] = Field(..., description="Array of binary outcomes: 1=Taken, 0=Not Taken")
    trace_string: str = Field(..., description="String representation e.g. '01010101'")
    taken_count: int
    not_taken_count: int
    taken_ratio_percent: float


class ErrorResponse(BaseModel):
    """Standardized error response payload."""
    error: str = Field(..., description="Machine-readable error code")
    message: str = Field(..., description="Detailed human-readable explanation")
    details: Optional[Dict[str, Any]] = None


# --- Phase 2: Benchmark Schemas ---

class BenchmarkRunRequest(BaseModel):
    """Configuration for running a 5-predictor comparative benchmark."""
    workloads: Optional[List[str]] = Field(
        None, description="List of workload IDs to run. Defaults to all standard workloads."
    )
    predictors: Optional[List[str]] = Field(
        None, description="List of predictor tokens. Defaults to the five final predictors."
    )
    length: int = Field(default=200, ge=8, le=5000, description="Branch trace length per workload (>= 8).")
    seed: Optional[int] = Field(default=None, description="Random seed for random and biased_random workloads. If None, a unique random seed is automatically generated.")
    timing: bool = Field(default=True, description="Measure execution time (best of 5 iterations).")
    generate_plots: bool = Field(default=True, description="Generate 4 publication-quality PNG charts.")


class BenchmarkRunResponse(BaseModel):
    """Summary returned immediately upon benchmark completion."""
    run_id: str
    status: str
    created_at: str
    length: int
    seed: int
    predictors: List[str]
    workloads: List[str]
    overall_summary: Dict[str, Any]
    output_files: Dict[str, str]
    message: str


class BenchmarkSummaryItem(BaseModel):
    """Summary metadata for a completed benchmark run stored on disk."""
    run_id: str
    created_at: Optional[str] = None
    seed: Optional[int] = Field(default=None, description="Random seed used in this run.")
    predictors: List[str]
    workloads: List[str]
    length: Optional[int] = None
    total_branches: Optional[int] = Field(default=None, description="Total pooled branches evaluated.")
    has_csv: bool
    has_json: bool
    has_plots: bool
    overall_summary: Optional[Dict[str, Any]] = None


class BenchmarkListResponse(BaseModel):
    """Response containing list of all historical benchmark runs."""
    runs: List[BenchmarkSummaryItem]
    count: int


class BenchmarkDetailResponse(BaseModel):
    """Detailed benchmark result data parsed from comparison_results.json."""
    run_id: str
    metadata: Dict[str, Any]
    overall: Dict[str, Any]
    workloads: Dict[str, str]
    rows: List[Dict[str, Any]]


# --- Phase 2: Live WebSocket Experiment Schemas ---

class ExperimentCommandType(str, Enum):
    START = "START"
    PAUSE = "PAUSE"
    RESUME = "RESUME"
    STEP = "STEP"
    STOP = "STOP"
    RESET = "RESET"
    SET_DELAY = "SET_DELAY"

