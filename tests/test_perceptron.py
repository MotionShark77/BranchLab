import pytest

from perceptron import PerceptronPredictor


def test_initial_weights_are_zero():
    predictor = PerceptronPredictor(history_length=4)

    assert predictor.weights == [0] * 5


def test_initial_prediction_is_taken():
    predictor = PerceptronPredictor(history_length=4)

    assert predictor.predict() == 1


def test_taken_outcome_updates_weights():
    predictor = PerceptronPredictor(history_length=4)

    predictor.update(1)

    assert predictor.weights[0] == 1
    assert predictor.weights[1:] == [-1, -1, -1, -1]


def test_not_taken_outcome_updates_weights():
    predictor = PerceptronPredictor(history_length=4)

    predictor.update(0)

    assert predictor.weights[0] == -1
    assert predictor.weights[1:] == [1, 1, 1, 1]


def test_history_length_remains_fixed():
    predictor = PerceptronPredictor(history_length=4)

    for outcome in [1, 0, 1, 1, 0, 1]:
        predictor.update(outcome)

    assert len(predictor.history) == 4


def test_invalid_outcome():
    predictor = PerceptronPredictor()

    with pytest.raises(ValueError):
        predictor.update(2)


def test_invalid_history_length():
    with pytest.raises(ValueError):
        PerceptronPredictor(history_length=0)


def test_invalid_threshold():
    with pytest.raises(ValueError):
        PerceptronPredictor(theta=0)
