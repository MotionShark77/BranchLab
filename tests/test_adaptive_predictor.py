import pytest

from adaptive_predictor import AdaptivePredictor


def test_starts_with_two_bit_predictor():
    predictor = AdaptivePredictor()

    assert predictor.active_name == "Two-Bit Counter"


def test_alternating_outcomes_trigger_recovery():
    predictor = AdaptivePredictor(
        window_size=8,
        error_threshold=4,
    )

    trace = [1, 0] * 10

    for actual in trace:
        prediction = predictor.predict()
        predictor.update(actual)

    assert predictor.active_name == "Perceptron"
    assert predictor.recovery_count == 1


def test_predictor_returns_prediction():
    predictor = AdaptivePredictor()

    prediction = predictor.predict()

    assert prediction in (0, 1)


def test_updates_both_predictors():
    predictor = AdaptivePredictor()

    predictor.predict()
    predictor.update(1)

    assert predictor.primary.state == 1
    assert len(predictor.alternative.history) == 8


def test_recovery_count_does_not_keep_increasing():
    predictor = AdaptivePredictor()

    for actual in [1, 0] * 20:
        predictor.predict()
        predictor.update(actual)

    assert predictor.recovery_count == 1


def test_invalid_outcome_is_rejected():
    predictor = AdaptivePredictor()

    with pytest.raises(ValueError):
        predictor.update(2)
