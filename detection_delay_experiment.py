from predictors import TwoBitPredictor
from perceptron import PerceptronPredictor
from adaptive_predictor import AdaptivePredictor
from hysteresis_predictor import HysteresisPredictor


def evaluate_transition(factory, warmup, transition, recovery_window=32):
    predictor = factory()

    # Train the predictor on the initial behavior.
    for actual in warmup:
        prediction = predictor.predict()
        predictor.update(actual)

    errors = []
    detection_delay = None
    previous_active = getattr(predictor, "active_name", None)

    # Evaluate the new behavior.
    for index, actual in enumerate(transition, start=1):
        prediction = predictor.predict()
        errors.append(int(prediction != actual))

        result = predictor.update(actual)

        active = getattr(predictor, "active_name", None)

        if (
            detection_delay is None
            and previous_active is not None
            and active != previous_active
        ):
            detection_delay = index

        previous_active = active

    measured_errors = errors[:recovery_window]

    return {
        "errors": sum(errors),
        "early_errors": sum(measured_errors),
        "accuracy": 100 * (len(errors) - sum(errors)) / len(errors),
        "detection_delay": detection_delay,
    }


def main():
    warmup = [1] * 100
    transition = [0] * 100

    predictors = {
        "Two-Bit Counter": TwoBitPredictor,
        "Perceptron": PerceptronPredictor,
        "Adaptive Predictor": AdaptivePredictor,
        "Hysteresis Predictor": HysteresisPredictor,
    }

    print("\nDETECTION DELAY EXPERIMENT")
    print("=" * 91)
    print(
        f"{'Predictor':<24}"
        f"{'Total Errors':>14}"
        f"{'First 32 Errors':>18}"
        f"{'Accuracy':>13}"
        f"{'Switch Delay':>17}"
    )
    print("-" * 91)

    for name, factory in predictors.items():
        result = evaluate_transition(factory, warmup, transition)

        delay = result["detection_delay"]
        delay_text = str(delay) if delay is not None else "N/A"

        print(
            f"{name:<24}"
            f"{result['errors']:>14}"
            f"{result['early_errors']:>18}"
            f"{result['accuracy']:>12.2f}%"
            f"{delay_text:>17}"
        )


if __name__ == "__main__":
    main()
