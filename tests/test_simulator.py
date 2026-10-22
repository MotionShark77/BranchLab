from perceptron import PerceptronPredictor
from predictors import TwoBitPredictor
from simulator import simulate


def test_empty_trace():
    results = simulate(TwoBitPredictor(), [])

    assert results["total"] == 0
    assert results["correct"] == 0
    assert results["mispredictions"] == 0
    assert results["accuracy"] == 0


def test_always_taken():
    results = simulate(TwoBitPredictor(), [1, 1, 1, 1])

    assert results["total"] == 4
    assert results["correct"] == 2
    assert results["mispredictions"] == 2
    assert results["accuracy"] == 50.0


def test_always_not_taken():
    results = simulate(TwoBitPredictor(), [0, 0, 0, 0])

    assert results["total"] == 4
    assert results["correct"] == 4
    assert results["mispredictions"] == 0
    assert results["accuracy"] == 100.0

def test_simulator_supports_perceptron():
    predictor = PerceptronPredictor(history_length=4)

    results = simulate(predictor, [1, 0, 1, 0])

    assert results["total"] == 4
    assert results["correct"] + results["mispredictions"] == 4

    for result in results["results"]:
        assert result["state"] is None
