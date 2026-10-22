from predictors import TwoBitPredictor
import pytest

from experiment import (
    run_random_experiments,
    compare_random_experiments,
)


def test_experiment_returns_expected_metrics():
    result = run_random_experiments(
        predictor_factory=TwoBitPredictor,
        seeds=[1, 2, 3],
        trace_length=100,
    )

    assert result["trials"] == 3
    assert 0 <= result["mean_accuracy"] <= 100
    assert result["std_accuracy"] >= 0
    assert result["min_accuracy"] <= result["max_accuracy"]
    assert len(result["accuracies"]) == 3

def test_experiment_rejects_empty_seeds():
    from predictors import TwoBitPredictor

    with pytest.raises(ValueError):
        run_random_experiments(
            TwoBitPredictor,
            seeds=[],
            trace_length=100,
        )


def test_experiment_rejects_invalid_trace_length():
    from predictors import TwoBitPredictor

    with pytest.raises(ValueError):
        run_random_experiments(
            TwoBitPredictor,
            seeds=[1],
            trace_length=0,
        )


def test_comparison_uses_both_predictors():
    results = compare_random_experiments(
        seeds=[1, 2],
        trace_length=100,
    )

    assert set(results) == {
        "Two-Bit Counter",
        "Perceptron",
    }

    assert results["Two-Bit Counter"]["trials"] == 2
    assert results["Perceptron"]["trials"] == 2
