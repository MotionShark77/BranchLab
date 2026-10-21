import pytest
from predictors import TwoBitPredictor


def test_initial_state():
    predictor = TwoBitPredictor()

    assert predictor.state == 0
    assert predictor.predict() == 0


def test_taken_increments_state():
    predictor = TwoBitPredictor()

    predictor.update(1)

    assert predictor.state == 1


def test_not_taken_decrements_state():
    predictor = TwoBitPredictor(initial_state=3)

    predictor.update(0)

    assert predictor.state == 2


def test_state_saturates_at_three():
    predictor = TwoBitPredictor(initial_state=3)

    predictor.update(1)

    assert predictor.state == 3


def test_state_saturates_at_zero():
    predictor = TwoBitPredictor(initial_state=0)

    predictor.update(0)

    assert predictor.state == 0


def test_invalid_outcome():
    predictor = TwoBitPredictor()

    with pytest.raises(ValueError):
        predictor.update(2)
