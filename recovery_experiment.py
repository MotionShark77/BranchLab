from adaptive_predictor import AdaptivePredictor
from predictors import TwoBitPredictor
from perceptron import PerceptronPredictor


def create_trace(phase_length=200):
    if phase_length < 8:
        raise ValueError("Phase length must be at least 8")

    return [
        [1] * phase_length,
        [0, 1] * (phase_length // 2),
        [0] * phase_length,
        [1] * phase_length,
    ]


def evaluate(predictor, phases):
    phase_errors = []
    total_errors = 0
    total_predictions = 0
    recovery_events = 0

    for phase in phases:
        errors = 0

        for actual in phase:
            prediction = predictor.predict()

            if prediction != actual:
                errors += 1
                total_errors += 1

            previous_recoveries = getattr(
                predictor, "recovery_count", 0
            )

            predictor.update(actual)

            current_recoveries = getattr(
                predictor, "recovery_count", 0
            )

            if current_recoveries > previous_recoveries:
                recovery_events += (
                    current_recoveries - previous_recoveries
                )

            total_predictions += 1

        phase_errors.append(errors)

    return {
        "accuracy": (
            100 * (total_predictions - total_errors)
            / total_predictions
        ),
        "errors": total_errors,
        "phase_errors": phase_errors,
        "recoveries": recovery_events,
    }


def main():
    phases = create_trace()

    predictors = {
        "Two-Bit Counter": TwoBitPredictor(),
        "Perceptron": PerceptronPredictor(),
        "Adaptive Predictor": AdaptivePredictor(),
    }

    print("\nRECOVERY EFFECTIVENESS EXPERIMENT")
    print("=" * 100)

    print(
        f"{'Predictor':<22}"
        f"{'Accuracy':>12}"
        f"{'Errors':>10}"
        f"{'Phase 1':>12}"
        f"{'Phase 2':>12}"
        f"{'Phase 3':>12}"
        f"{'Phase 4':>12}"
        f"{'Recoveries':>12}"
    )

    print("-" * 100)

    for name, predictor in predictors.items():
        result = evaluate(predictor, phases)
        phase_errors = result["phase_errors"]

        print(
            f"{name:<22}"
            f"{result['accuracy']:>11.2f}%"
            f"{result['errors']:>10}"
            f"{phase_errors[0]:>12}"
            f"{phase_errors[1]:>12}"
            f"{phase_errors[2]:>12}"
            f"{phase_errors[3]:>12}"
            f"{result['recoveries']:>12}"
        )


if __name__ == "__main__":
    main()
