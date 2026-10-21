from predictors import TwoBitPredictor
from benchmark import benchmark_predictor


def test_benchmark_returns_all_workloads():
    workloads = {
        "Taken": [1, 1, 1, 1],
        "Not Taken": [0, 0, 0, 0],
    }

    results = benchmark_predictor(TwoBitPredictor, workloads)

    assert set(results.keys()) == {"Taken", "Not Taken"}


def test_benchmark_uses_fresh_predictors():
    workloads = {
        "Taken": [1, 1, 1, 1],
        "Not Taken": [0, 0, 0, 0],
    }

    results = benchmark_predictor(TwoBitPredictor, workloads)

    assert results["Taken"]["accuracy"] == 50.0
    assert results["Not Taken"]["accuracy"] == 100.0


def test_benchmark_handles_empty_workload():
    workloads = {"Empty": []}

    results = benchmark_predictor(TwoBitPredictor, workloads)

    assert results["Empty"]["total"] == 0
    assert results["Empty"]["accuracy"] == 0
