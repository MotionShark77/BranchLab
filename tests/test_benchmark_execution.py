"""Validation tests for BranchLab benchmark execution, determinism, reproducibility,
unique run ID generation, and five-predictor metric integrity.
"""

import json
from pathlib import Path
import pytest
from fastapi.testclient import TestClient

from backend.comparison import (
    FINAL_PREDICTORS,
    build_workloads,
    evaluate,
    make_run_directory,
    run_comparison,
)
from backend.three_bit_fsm import ThreeBitFSM
from server.app import app
from server.hardware_manager import manager


@pytest.fixture(autouse=True)
def clean_state():
    manager._is_busy = False
    with TestClient(app) as client:
        client.post("/api/hardware/disconnect")
        yield
        client.post("/api/hardware/disconnect")
        manager._is_busy = False


def test_unique_run_directory_creation(tmp_path):
    """Verify that multiple make_run_directory calls generate unique directories."""
    dir1 = make_run_directory(base=str(tmp_path))
    dir2 = make_run_directory(base=str(tmp_path))
    assert dir1.exists()
    assert dir2.exists()
    assert dir1.name != dir2.name


def test_benchmark_reproducibility_same_seed():
    """Verify that running with the same seed reproduces identical traces and accuracy."""
    res1 = run_comparison(
        predictors=list(FINAL_PREDICTORS),
        length=50,
        seed=12345,
        timing=False,
    )
    res2 = run_comparison(
        predictors=list(FINAL_PREDICTORS),
        length=50,
        seed=12345,
        timing=False,
    )

    # Identical traces for all workloads
    assert res1["workloads"] == res2["workloads"]
    # Identical predictions and accuracy
    assert len(res1["rows"]) == len(res2["rows"])
    for r1, r2 in zip(res1["rows"], res2["rows"]):
        assert r1["predictor"] == r2["predictor"]
        assert r1["workload"] == r2["workload"]
        assert r1["correct_predictions"] == r2["correct_predictions"]
        assert r1["accuracy_percent"] == r2["accuracy_percent"]
        assert r1["predictions"] == r2["predictions"]


def test_benchmark_variation_different_seeds():
    """Verify that different seeds produce different random traces and dynamic accuracy."""
    res_a = run_comparison(
        predictors=list(FINAL_PREDICTORS),
        length=100,
        seed=11111,
        timing=False,
    )
    res_b = run_comparison(
        predictors=list(FINAL_PREDICTORS),
        length=100,
        seed=99999,
        timing=False,
    )

    # Random workloads must differ
    assert res_a["workloads"]["random"] != res_b["workloads"]["random"]
    assert res_a["workloads"]["biased_random"] != res_b["workloads"]["biased_random"]

    # Deterministic workloads must remain invariant
    assert res_a["workloads"]["loop"] == res_b["workloads"]["loop"]
    assert res_a["workloads"]["alternating"] == res_b["workloads"]["alternating"]


def test_three_bit_fsm_independent_calculation():
    """Verify Three-Bit FSM software simulation evaluates saturating counter states."""
    fsm = ThreeBitFSM()
    assert fsm.get_state() == (1, 0, 0)
    assert fsm.predict() == 0  # t2 bit

    # Taken outcome transitions: 100 -> 110 (predicts 1)
    fsm.update(1)
    assert fsm.get_state() == (1, 1, 0)
    assert fsm.predict() == 1

    # Another taken transitions: 110 -> 111 (saturates strongly taken)
    fsm.update(1)
    assert fsm.get_state() == (1, 1, 1)
    assert fsm.predict() == 1

    # Not taken transitions: 111 -> 010 -> next equations
    # Test evaluation over a trace
    trace = [1, 1, 1, 0, 0, 0]
    row = evaluate("three_bit_fsm", trace, timing=False)
    assert row["total_branches"] == 6
    assert row["correct_predictions"] + row["incorrect_predictions"] == 6
    assert row["source"] == "software_simulation"
    assert "Python reference model" in row["source_note"]


def test_api_random_seed_mode_auto_generates_seeds():
    """Verify API POST /api/benchmark/run with seed=None generates random seeds."""
    with TestClient(app) as client:
        # Run 1 without seed
        res1 = client.post(
            "/api/benchmark/run",
            json={
                "workloads": ["random"],
                "predictors": ["perceptron"],
                "length": 20,
                "seed": None,
                "timing": False,
                "generate_plots": False,
            },
        )
        assert res1.status_code == 200
        data1 = res1.json()
        seed1 = data1["seed"]
        assert isinstance(seed1, int)

        # Run 2 without seed
        res2 = client.post(
            "/api/benchmark/run",
            json={
                "workloads": ["random"],
                "predictors": ["perceptron"],
                "length": 20,
                "seed": None,
                "timing": False,
                "generate_plots": False,
            },
        )
        assert res2.status_code == 200
        data2 = res2.json()
        seed2 = data2["seed"]
        assert isinstance(seed2, int)

        # Unique run IDs
        assert data1["run_id"] != data2["run_id"]


def test_api_all_five_predictors_evaluated_and_persisted():
    """Verify that all five predictors are evaluated and persisted without hardcoding."""
    with TestClient(app) as client:
        res = client.post(
            "/api/benchmark/run",
            json={
                "length": 15,
                "seed": 777,
                "timing": False,
                "generate_plots": False,
            },
        )
        assert res.status_code == 200
        data = res.json()
        run_id = data["run_id"]

        overall = data["overall_summary"]
        for p in FINAL_PREDICTORS:
            assert p in overall
            stat = overall[p]
            assert "total_branches" in stat
            assert "correct_predictions" in stat
            assert "accuracy_percent" in stat
            # Verify exact dynamic formula: acc = correct / total * 100
            expected_acc = 100.0 * stat["correct_predictions"] / stat["total_branches"]
            assert pytest.approx(stat["accuracy_percent"], rel=1e-4) == expected_acc

        # Verify historical listing includes seed and total_branches
        list_res = client.get("/api/benchmark/results")
        assert list_res.status_code == 200
        runs = list_res.json()["runs"]
        current = next((r for r in runs if r["run_id"] == run_id), None)
        assert current is not None
        assert current["seed"] == 777
        assert current["length"] == 15
        assert current["total_branches"] == 15 * 9  # 9 workloads * 15 branches
        assert current["has_json"] is True
        assert current["has_csv"] is True

        # Verify export CSV and JSON files
        csv_res = client.get(f"/api/benchmark/export/{run_id}/csv")
        assert csv_res.status_code == 200
        assert "three_bit_fsm" in csv_res.text

        json_res = client.get(f"/api/benchmark/export/{run_id}/json")
        assert json_res.status_code == 200
        detail = json_res.json()
        assert detail["metadata"]["seed"] == 777
        assert detail["metadata"]["source"] == "software_simulation"


def test_api_historical_run_selection_preserves_data():
    """Verify that selecting an older run from history returns that run's exact data."""
    with TestClient(app) as client:
        # Fetch canonical historical run
        canonical_id = "run_20261114_181637"
        res = client.get(f"/api/benchmark/results/{canonical_id}")
        assert res.status_code == 200
        data = res.json()
        assert data["run_id"] == canonical_id
        assert data["metadata"]["seed"] == 12345
        assert data["metadata"]["length"] == 200

        # Three-Bit FSM software model ground truth on canonical run: 1416 / 1800 = 78.67%
        fsm_overall = data["overall"]["three_bit_fsm"]
        assert fsm_overall["correct_predictions"] == 1416
        assert fsm_overall["total_branches"] == 1800
        assert pytest.approx(fsm_overall["accuracy_percent"], rel=1e-3) == 78.66666666666667


def test_historical_switching_no_stale_data():
    """Verify switching between two historical runs returns completely distinct metadata and metrics."""
    with TestClient(app) as client:
        # Create Run Alpha with seed 33333
        res_a = client.post(
            "/api/benchmark/run",
            json={"workloads": ["random", "loop"], "length": 25, "seed": 33333, "timing": False, "generate_plots": False},
        )
        assert res_a.status_code == 200
        run_a_id = res_a.json()["run_id"]

        # Create Run Beta with seed 44444
        res_b = client.post(
            "/api/benchmark/run",
            json={"workloads": ["random", "loop"], "length": 25, "seed": 44444, "timing": False, "generate_plots": False},
        )
        assert res_b.status_code == 200
        run_b_id = res_b.json()["run_id"]

        # Fetch Run A
        fetch_a1 = client.get(f"/api/benchmark/results/{run_a_id}").json()
        assert fetch_a1["metadata"]["seed"] == 33333
        assert fetch_a1["run_id"] == run_a_id

        # Fetch Run B (confirming switch)
        fetch_b = client.get(f"/api/benchmark/results/{run_b_id}").json()
        assert fetch_b["metadata"]["seed"] == 44444
        assert fetch_b["run_id"] == run_b_id
        assert fetch_b["run_id"] != fetch_a1["run_id"]

        # Re-fetch Run A (ensure no stale data from Run B)
        fetch_a2 = client.get(f"/api/benchmark/results/{run_a_id}").json()
        assert fetch_a2["metadata"]["seed"] == 33333
        assert fetch_a2["run_id"] == run_a_id
        assert fetch_a2["overall"] == fetch_a1["overall"]
        assert fetch_a2["rows"] == fetch_a1["rows"]


def test_secrets_random_seed_distinctiveness():
    """Verify successive random seed executions receive distinct seeds and run IDs."""
    with TestClient(app) as client:
        seeds = set()
        run_ids = set()
        for _ in range(4):
            res = client.post(
                "/api/benchmark/run",
                json={"workloads": ["loop"], "length": 10, "seed": None, "timing": False, "generate_plots": False},
            )
            assert res.status_code == 200
            data = res.json()
            seeds.add(data["seed"])
            run_ids.add(data["run_id"])

        # All 4 runs should have unique seeds and unique run IDs
        assert len(seeds) == 4
        assert len(run_ids) == 4


