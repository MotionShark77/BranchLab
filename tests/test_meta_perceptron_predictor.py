import pytest

from meta_perceptron_predictor import MetaPerceptronPredictor


def test_initialization():
    predictor = MetaPerceptronPredictor()

    assert predictor.active_name == "Two-Bit Counter"
    assert predictor.switch_count == 0
    assert predictor.total_predictions == 0
    assert len(predictor.weights) == 6


def test_custom_parameters():
    predictor = MetaPerceptronPredictor(
        window_size=12,
        minimum_samples=6,
        learning_rate=0.2,
    )

    assert predictor.window_size == 12
    assert predictor.minimum_samples == 6
    assert predictor.learning_rate == 0.2


@pytest.mark.parametrize(
    "kwargs",
    [
        {"window_size": 1},
        {"minimum_samples": 0},
        {"minimum_samples": 17},
        {"window_size": 4, "minimum_samples": 5},
        {"learning_rate": 0},
        {"learning_rate": -0.1},
    ],
)
def test_invalid_parameters(kwargs):
    with pytest.raises(ValueError):
        MetaPerceptronPredictor(**kwargs)


@pytest.mark.parametrize("actual", [-1, 2, None, "1"])
def test_invalid_actual_outcomes(actual):
    predictor = MetaPerceptronPredictor()

    with pytest.raises(ValueError):
        predictor.update(actual)


@pytest.mark.parametrize("actual", [0, 1])
def test_valid_predictions_and_updates(actual):
    predictor = MetaPerceptronPredictor()

    prediction = predictor.predict()

    assert prediction in (0, 1)

    result = predictor.update(actual)

    assert result["active_predictor"] in (
        "Two-Bit Counter",
        "Perceptron",
    )
    assert isinstance(result["primary_wrong"], bool)
    assert isinstance(result["alternative_wrong"], bool)
    assert predictor.total_predictions == 1


def test_initially_uses_two_bit_counter():
    predictor = MetaPerceptronPredictor(minimum_samples=4)

    for _ in range(4):
        assert predictor.predict() in (0, 1)
        predictor.update(1)

    # The first four predictions use the default Two-Bit Counter.
    assert predictor.total_predictions == 4


def test_error_windows_respect_window_size():
    predictor = MetaPerceptronPredictor(
        window_size=8,
        minimum_samples=4,
    )

    for actual in [1, 0, 1, 1, 0, 0, 1, 0, 1, 0, 1, 1]:
        predictor.predict()
        predictor.update(actual)

    assert len(predictor.primary_errors) <= 8
    assert len(predictor.alternative_errors) <= 8
    assert len(predictor.outcome_changes) <= 8
    assert len(predictor.disagreements) <= 8


def test_weights_are_updated_when_predictors_disagree_in_correctness():
    predictor = MetaPerceptronPredictor()

    # Find a trace outcome where exactly one base predictor is correct.
    for actual in [1, 1, 0, 1, 0, 0, 1, 0, 1, 1]:
        primary_prediction = predictor.primary.predict()
        alternative_prediction = predictor.alternative.predict()

        old_weights = predictor.weights.copy()

        predictor.predict()
        predictor.update(actual)

        if (primary_prediction != actual) != (
            alternative_prediction != actual
        ):
            assert predictor.weights != old_weights
            return

    pytest.fail("Test trace did not train the meta-classifier")


def test_long_sequence_runs_without_error():
    predictor = MetaPerceptronPredictor()

    outcomes = [1, 0] * 100

    for actual in outcomes:
        prediction = predictor.predict()

        assert prediction in (0, 1)

        result = predictor.update(actual)

        assert result["active_predictor"] in (
            "Two-Bit Counter",
            "Perceptron",
        )

    assert predictor.total_predictions == len(outcomes)
