import pytest

from hysteresis_predictor import HysteresisPredictor


def test_starts_with_two_bit_counter():
    predictor = HysteresisPredictor()

    assert predictor.active_name == "Two-Bit Counter"


def test_predict_returns_binary_outcome():
    predictor = HysteresisPredictor()

    assert predictor.predict() in (0, 1)


def test_update_returns_comparison_metrics():
    predictor = HysteresisPredictor()

    result = predictor.update(1)

    assert "primary_prediction" in result
    assert "alternative_prediction" in result
    assert "active_predictor" in result
    assert "switch_count" in result


def test_both_predictors_learn():
    predictor = HysteresisPredictor()

    predictor.update(1)

    assert predictor.total_predictions == 1
    assert len(predictor.primary_errors) == 1
    assert len(predictor.alternative_errors) == 1


def test_invalid_outcome_is_rejected():
    predictor = HysteresisPredictor()

    with pytest.raises(ValueError):
        predictor.update(2)


def test_invalid_window_size_is_rejected():
    with pytest.raises(ValueError):
        HysteresisPredictor(window_size=1)


def test_invalid_switch_margin_is_rejected():
    with pytest.raises(ValueError):
        HysteresisPredictor(switch_margin=0)


def test_invalid_minimum_samples_is_rejected():
    with pytest.raises(ValueError):
        HysteresisPredictor(
            window_size=8,
            minimum_samples=9,
        )


def test_switch_count_is_nonnegative():
    predictor = HysteresisPredictor()

    for actual in [1, 0] * 20:
        predictor.update(actual)

    assert predictor.switch_count >= 0
