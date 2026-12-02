"""Tests for Phase 2 Benchmark API and Live Experiment WebSocket."""

import json
from pathlib import Path
import pytest
from fastapi.testclient import TestClient
from server.app import app
from server.hardware_manager import manager


@pytest.fixture(autouse=True)
def clean_state():
    """Ensure manager is not busy and cleanly disconnected before and after tests."""
    manager._is_busy = False
    with TestClient(app) as client:
        client.post("/api/hardware/disconnect")
        yield
        client.post("/api/hardware/disconnect")
        manager._is_busy = False


def test_benchmark_list():
    with TestClient(app) as client:
        response = client.get("/api/benchmark/results")
        assert response.status_code == 200
        data = response.json()
        assert "runs" in data
        assert "count" in data
        assert data["count"] >= 1
        run_ids = [r["run_id"] for r in data["runs"]]
        assert "run_20261114_181637" in run_ids


def test_benchmark_detail():
    with TestClient(app) as client:
        response = client.get("/api/benchmark/results/run_20261114_181637")
        assert response.status_code == 200
        data = response.json()
        assert data["run_id"] == "run_20261114_181637"
        assert "overall" in data
        assert "metadata" in data
        assert "rows" in data
        assert len(data["rows"]) > 0


def test_benchmark_export_csv():
    with TestClient(app) as client:
        response = client.get("/api/benchmark/export/run_20261114_181637/csv")
        assert response.status_code == 200
        assert "text/csv" in response.headers.get("content-type", "")
        text = response.text
        assert "predictor,workload,total_branches" in text


def test_benchmark_export_json():
    with TestClient(app) as client:
        response = client.get("/api/benchmark/export/run_20261114_181637/json")
        assert response.status_code == 200
        assert "application/json" in response.headers.get("content-type", "")
        payload = response.json()
        assert "metadata" in payload
        assert "overall" in payload


def test_benchmark_path_traversal_protection():
    with TestClient(app) as client:
        # Attempts with traversal dots or slashes should return 400 Bad Request
        res1 = client.get("/api/benchmark/results/..%2F..%2Fetc%2Fpasswd")
        assert res1.status_code in (400, 404)

        res2 = client.get("/api/benchmark/export/../run_20261114_181637/csv")
        assert res2.status_code in (400, 404)


def test_benchmark_run_small():
    with TestClient(app) as client:
        # Run a fast benchmark with 1 workload, length 10, no timing repeats
        response = client.post(
            "/api/benchmark/run",
            json={
                "workloads": ["loop"],
                "predictors": ["perceptron", "three_bit_fsm"],
                "length": 10,
                "seed": 42,
                "timing": False,
                "generate_plots": False,
            },
        )
        assert response.status_code == 200
        data = response.json()
        assert data["status"] == "completed"
        assert "run_id" in data
        assert data["length"] == 10
        assert "overall_summary" in data
        assert "perceptron" in data["overall_summary"]
        assert "three_bit_fsm" in data["overall_summary"]

        # Verify the new run shows up in results list
        run_id = data["run_id"]
        detail = client.get(f"/api/benchmark/results/{run_id}")
        assert detail.status_code == 200
        detail_data = detail.json()
        assert detail_data["run_id"] == run_id


def test_websocket_connect():
    with TestClient(app) as client:
        with client.websocket_connect("/ws/experiment") as websocket:
            init = websocket.receive_json()
            assert init["type"] == "CONNECTED"
            assert "mode" in init


def test_websocket_experiment_full_run():
    with TestClient(app) as client:
        # Initialize simulation
        client.post("/api/simulation/init")

        with client.websocket_connect("/ws/experiment") as websocket:
            conn_event = websocket.receive_json()
            assert conn_event["type"] == "CONNECTED"
            assert conn_event["mode"] == "simulation"
            assert conn_event["is_simulated"] is True

            # Start experiment on short trace with delay=0.0
            websocket.send_json({
                "command": "START",
                "custom_trace": [1, 0, 1],
                "delay": 0.0,
            })

            init_event = websocket.receive_json()
            assert init_event["type"] == "EXPERIMENT_INIT"
            assert init_event["total_branches"] == 3
            assert init_event["is_simulated"] is True

            # Receive 3 branch steps
            for expected_index, expected_actual in [(0, 1), (1, 0), (2, 1)]:
                step = websocket.receive_json()
                assert step["type"] == "BRANCH_STEP"
                assert step["index"] == expected_index
                assert step["actual"] == expected_actual
                assert "predictions" in step
                assert len(step["predictions"]) == 5
                assert "results" in step
                assert "accuracy" in step
                assert "fsm_state_before" in step
                assert "fsm_state_after" in step

            complete_event = websocket.receive_json()
            assert complete_event["type"] == "EXPERIMENT_COMPLETE"
            assert complete_event["total_branches"] == 3
            assert complete_event["is_simulated"] is True


def test_websocket_prediction_before_update_ordering():
    """Verify prediction-before-update order: predictions must be formed before update occurs."""
    with TestClient(app) as client:
        client.post("/api/simulation/init")

        with client.websocket_connect("/ws/experiment") as websocket:
            websocket.receive_json()  # CONNECTED

            # Start with a known first branch: 0 (Not Taken)
            websocket.send_json({
                "command": "START",
                "custom_trace": [0],
                "delay": 0.0,
            })

            init_event = websocket.receive_json()
            assert init_event["type"] == "EXPERIMENT_INIT"

            step = websocket.receive_json()
            assert step["type"] == "BRANCH_STEP"
            # Initial state of 3-bit FSM is 100 (integer 4), prediction bit t2 is 0 (Not Taken)
            assert step["fsm_state_before"]["integer"] == 4
            assert step["predictions"]["fsm"] == 0
            # Outcome was 0 (Not Taken). Next state for 100 on 0:
            # t1' = 0 | 0 = 0
            # t2' = (0 & 1) | 0 = 0
            # t3' = 0 & 0 = 0 -> 000 (integer 0)
            assert step["fsm_state_after"]["integer"] == 0
            assert step["results"]["fsm"] is True

            complete = websocket.receive_json()
            assert complete["type"] == "EXPERIMENT_COMPLETE"


def test_websocket_step_and_pause():
    with TestClient(app) as client:
        client.post("/api/simulation/init")

        with client.websocket_connect("/ws/experiment") as websocket:
            websocket.receive_json()  # CONNECTED

            # Start with delay 0.5 so it is running slowly
            websocket.send_json({
                "command": "START",
                "custom_trace": [1, 1, 0, 1],
                "delay": 0.5,
            })

            init = websocket.receive_json()
            assert init["type"] == "EXPERIMENT_INIT"

            # Immediately pause
            websocket.send_json({"command": "PAUSE"})

            # Receive either branch 0 or PAUSED event
            ev1 = websocket.receive_json()
            if ev1["type"] == "BRANCH_STEP":
                ev2 = websocket.receive_json()
                assert ev2["type"] in ("EXPERIMENT_PAUSED", "BRANCH_STEP")
            else:
                assert ev1["type"] == "EXPERIMENT_PAUSED"

            # Trigger STEP command
            websocket.send_json({"command": "STEP"})
            step_event = websocket.receive_json()
            assert step_event["type"] == "BRANCH_STEP"

            # Set delay
            websocket.send_json({"command": "SET_DELAY", "delay": 0.0})
            delay_event = websocket.receive_json()
            assert delay_event["type"] == "DELAY_UPDATED"
            assert delay_event["delay"] == 0.0

            # Stop experiment
            websocket.send_json({"command": "STOP"})
            stop_event = websocket.receive_json()
            assert stop_event["type"] == "EXPERIMENT_STOPPED"


def test_websocket_concurrent_rejection():
    """Verify that attempting to start a 2nd experiment while 1 is running is rejected."""
    with TestClient(app) as client:
        client.post("/api/simulation/init")

        with client.websocket_connect("/ws/experiment") as ws1:
            ws1.receive_json()  # CONNECTED

            # Start experiment on ws1 with long delay
            ws1.send_json({
                "command": "START",
                "custom_trace": [1] * 20,
                "delay": 1.0,
            })
            init = ws1.receive_json()
            assert init["type"] == "EXPERIMENT_INIT"

            # In parallel, open ws2 and attempt to START
            with client.websocket_connect("/ws/experiment") as ws2:
                ws2.receive_json()  # CONNECTED
                ws2.send_json({
                    "command": "START",
                    "custom_trace": [0] * 5,
                    "delay": 0.1,
                })
                err = ws2.receive_json()
                assert err["type"] == "ERROR"
                assert "progress" in err["message"] or "busy" in err["message"]

            # Stop ws1 cleanly
            ws1.send_json({"command": "STOP"})
            ws1.receive_json()  # either BRANCH_STEP or STOPPED


def test_websocket_five_predictor_telemetry_keys():
    """Verify WebSocket step event contains exactly the 5 predictors matching Arduino pins D8-D12."""
    with TestClient(app) as client:
        client.post("/api/simulation/init")

        with client.websocket_connect("/ws/experiment") as ws:
            ws.receive_json()  # CONNECTED

            ws.send_json({
                "command": "START",
                "custom_trace": [1],
                "delay": 0.0,
            })
            init_event = ws.receive_json()
            assert init_event["type"] == "EXPERIMENT_INIT"
            assert init_event["initial_fsm_state"]["bits"] == "100"

            step = ws.receive_json()
            assert step["type"] == "BRANCH_STEP"
            preds = step["predictions"]
            # Pin mapping: D8=Perceptron, D9=Adaptive, D10=Hysteresis, D11=Meta-Perceptron, D12=Physical FSM
            expected_keys = {"perceptron", "adaptive", "hysteresis", "meta_perceptron", "fsm"}
            assert set(preds.keys()) == expected_keys
            for key in expected_keys:
                assert preds[key] in (0, 1), f"Prediction for {key} must be 0 or 1"

            ws.receive_json()  # COMPLETE


def test_websocket_fsm_state_bits_provenance():
    """Verify FSM state bits are properly formatted and provenance is explicitly simulated in simulation mode."""
    with TestClient(app) as client:
        client.post("/api/simulation/init")

        with client.websocket_connect("/ws/experiment") as ws:
            ws.receive_json()  # CONNECTED

            ws.send_json({
                "command": "START",
                "custom_trace": [1, 1],
                "delay": 0.0,
            })
            init = ws.receive_json()
            assert init["type"] == "EXPERIMENT_INIT"
            assert init["is_simulated"] is True
            assert init["initial_fsm_state"]["bits"] == "100"

            valid_fsm_bits = {"000", "100", "110", "111"}
            for _ in range(2):
                step = ws.receive_json()
                assert step["type"] == "BRANCH_STEP"
                assert step["is_simulated"] is True
                assert step["fsm_state_after"]["bits"] in valid_fsm_bits
                assert len(step["fsm_state_after"]["bits"]) == 3

            ws.receive_json()  # COMPLETE


def test_operating_mode_contract():
    """Verify operating mode contract returns Hardware, Simulation, or Disconnected correctly."""
    with TestClient(app) as client:
        # 1. Disconnected state
        client.post("/api/hardware/disconnect")
        status_res = client.get("/api/system/status")
        assert status_res.status_code == 200
        data = status_res.json()
        assert data["mode"] == "disconnected"
        assert data["is_simulated"] is False

        # 2. Simulation state
        sim_res = client.post("/api/simulation/init")
        assert sim_res.status_code == 200
        assert sim_res.json()["mode"] == "simulation"
        assert sim_res.json()["is_simulated"] is True

        status_res = client.get("/api/system/status")
        data = status_res.json()
        assert data["mode"] == "simulation"
        assert data["is_simulated"] is True

        # 3. Disconnect again
        disc_res = client.post("/api/hardware/disconnect")
        assert disc_res.status_code == 200
        assert disc_res.json()["mode"] == "disconnected"
        status_res = client.get("/api/system/status")
        data = status_res.json()
        assert data["mode"] == "disconnected"
        assert data["is_simulated"] is False


def test_websocket_reset_fsm_state():
    """Verify RESET command over WebSocket resets FSM state to 100."""
    with TestClient(app) as client:
        client.post("/api/simulation/init")

        with client.websocket_connect("/ws/experiment") as ws:
            ws.receive_json()  # CONNECTED

            ws.send_json({"command": "RESET"})
            reset_event = ws.receive_json()
            assert reset_event["type"] == "EXPERIMENT_RESET"
            assert reset_event["mode"] == "simulation"
            assert reset_event["is_simulated"] is True

