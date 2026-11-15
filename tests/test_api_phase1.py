"""Tests for Phase 1 FastAPI endpoints."""

import pytest
from fastapi.testclient import TestClient
from server.app import app
from server.schemas import OperatingMode


@pytest.fixture
def client():
    with TestClient(app) as test_client:
        # Ensure starts disconnected
        test_client.post("/api/hardware/disconnect")
        yield test_client
        # Ensure clean teardown
        test_client.post("/api/hardware/disconnect")


def test_root_endpoint(client):
    response = client.get("/")
    assert response.status_code == 200
    data = response.json()
    assert data["project"] == "BranchLab Hardware-in-the-Loop Branch Predictor"
    assert data["docs"] == "/docs"


def test_openapi_docs(client):
    response = client.get("/openapi.json")
    assert response.status_code == 200
    schema = response.json()
    assert schema["info"]["title"] == "BranchLab Engineering API Bridge"
    assert "/api/system/health" in schema["paths"]
    assert "/api/system/status" in schema["paths"]
    assert "/api/hardware/ports" in schema["paths"]
    assert "/api/hardware/connect" in schema["paths"]
    assert "/api/hardware/disconnect" in schema["paths"]
    assert "/api/simulation/init" in schema["paths"]
    assert "/api/workloads" in schema["paths"]
    assert "/api/workloads/preview" in schema["paths"]


def test_system_health(client):
    response = client.get("/api/system/health")
    assert response.status_code == 200
    data = response.json()
    assert data["status"] == "healthy"
    assert "timestamp" in data
    assert data["version"] == "1.0.0"


def test_system_status_initial(client):
    response = client.get("/api/system/status")
    assert response.status_code == 200
    data = response.json()
    assert data["mode"] == OperatingMode.DISCONNECTED.value
    assert data["is_simulated"] is False
    assert data["is_busy"] is False
    assert data["port"] is None
    assert "DISCONNECTED" in data["telemetry_notice"]


def test_list_ports(client):
    response = client.get("/api/hardware/ports")
    assert response.status_code == 200
    data = response.json()
    assert "ports" in data
    assert "count" in data
    assert isinstance(data["ports"], list)
    assert data["count"] == len(data["ports"])


def test_hardware_connect_invalid_port(client):
    # Attempting to connect to a nonexistent serial port should fail gracefully
    response = client.post(
        "/api/hardware/connect",
        json={"port": "NONEXISTENT_PORT_12345", "baudrate": 9600, "timeout": 0.5},
    )
    assert response.status_code in (400, 500)
    data = response.json()
    assert "detail" in data or "message" in data


def test_simulation_init_and_status(client):
    # Initialize simulation mode
    response = client.post("/api/simulation/init", json={"predictor": "three_bit_fsm"})
    assert response.status_code == 200
    data = response.json()
    assert data["success"] is True
    assert data["mode"] == OperatingMode.SIMULATION.value
    assert data["is_simulated"] is True
    assert data["ping_response"] == "PONG,BranchLab,1"
    assert "SIMULATION ONLY" in data["telemetry_notice"]

    # Verify status endpoint reflects simulation mode
    status_resp = client.get("/api/system/status")
    assert status_resp.status_code == 200
    status_data = status_resp.json()
    assert status_data["mode"] == OperatingMode.SIMULATION.value
    assert status_data["is_simulated"] is True
    assert "SOFTWARE SIMULATION" in status_data["telemetry_notice"]

    # Safely disconnect
    disc_resp = client.post("/api/hardware/disconnect")
    assert disc_resp.status_code == 200
    disc_data = disc_resp.json()
    assert disc_data["success"] is True
    assert disc_data["mode"] == OperatingMode.DISCONNECTED.value

    # Check status is back to disconnected
    status_after = client.get("/api/system/status").json()
    assert status_after["mode"] == OperatingMode.DISCONNECTED.value
    assert status_after["is_simulated"] is False


def test_list_workloads(client):
    response = client.get("/api/workloads")
    assert response.status_code == 200
    data = response.json()
    assert data["count"] >= 9
    ids = [w["id"] for w in data["workloads"]]
    assert "loop" in ids
    assert "alternating" in ids
    assert "mostly_not_taken" in ids
    assert "random" in ids
    assert "nested_loop" in ids


def test_workload_preview_alternating(client):
    response = client.post(
        "/api/workloads/preview",
        json={"workload_id": "alternating", "length": 20, "seed": 12345},
    )
    assert response.status_code == 200
    data = response.json()
    assert data["workload_id"] == "alternating"
    assert data["length"] == 20
    assert len(data["trace"]) == 20
    assert data["trace"][:4] == [0, 1, 0, 1]
    assert data["taken_count"] == 10
    assert data["not_taken_count"] == 10
    assert data["taken_ratio_percent"] == 50.0


def test_workload_preview_loop(client):
    response = client.post(
        "/api/workloads/preview",
        json={"workload_id": "loop", "length": 16, "seed": 12345},
    )
    assert response.status_code == 200
    data = response.json()
    assert data["length"] == 16
    # 7 ones, 1 zero repeated twice
    assert data["trace"] == [1, 1, 1, 1, 1, 1, 1, 0, 1, 1, 1, 1, 1, 1, 1, 0]


def test_workload_preview_invalid(client):
    response = client.post(
        "/api/workloads/preview",
        json={"workload_id": "invalid_workload_xyz", "length": 20},
    )
    assert response.status_code == 400
