from predictors import TwoBitPredictor
from perceptron import PerceptronPredictor
from adaptive_predictor import AdaptivePredictor
from hysteresis_predictor import HysteresisPredictor
from meta_perceptron_predictor import MetaPerceptronPredictor


def create_predictors():
    return {
        "Two-Bit Counter": TwoBitPredictor,
        "Perceptron": PerceptronPredictor,
        "Adaptive Predictor": AdaptivePredictor,
        "Hysteresis Predictor": lambda: HysteresisPredictor(
            window_size=16,
            switch_margin=0.05,
            minimum_samples=4,
        ),
        "Meta-Perceptron": lambda: MetaPerceptronPredictor(
            window_size=16,
            minimum_samples=8,
            learning_rate=0.1,
            switch_margin=0.05,
            switch_cooldown=8,
        ),
    }


def create_transition_trace(phase_length=200):
    if phase_length < 100:
        raise ValueError("phase_length must be at least 100")

    return (
        [1] * phase_length
        + [0] * phase_length
        + [1, 0] * (phase_length // 2)
        + [1] * phase_length
    )


def evaluate_transition(predictor_factory, trace, phase_length):
    predictor = predictor_factory()

    windows = [10, 25, 50, 100]
    errors_after_transition = {window: [] for window in windows}

    total_errors = 0
    switch_count = 0

    transition_points = [
        phase_length,
        2 * phase_length,
        3 * phase_length,
    ]

    for index, actual in enumerate(trace):
        prediction = predictor.predict()

        if prediction != actual:
            total_errors += 1

        result = predictor.update(actual)

        if isinstance(result, dict):
            switch_count = result.get("switch_count", switch_count)

        for transition in transition_points:
            distance = index - transition

            if 0 <= distance < 100:
                for window in windows:
                    if distance < window:
                        errors_after_transition[window].append(
                            (transition, index, prediction != actual)
                        )

    transition_summary = {}

    for window in windows:
        rates = []

        for transition in transition_points:
            observations = [
                error
                for point, index, error
                in errors_after_transition[window]
                if point == transition
            ]

            if observations:
                rates.append(
                    100 * sum(observations) / len(observations)
                )

        transition_summary[window] = rates

    return {
        "total_errors": total_errors,
        "accuracy": 100 * (len(trace) - total_errors) / len(trace),
        "switches": switch_count,
        "transition_error_rates": transition_summary,
    }


def main():
    phase_length = 200
    trace = create_transition_trace(phase_length)

    print("\nTRANSITION ADAPTATION EXPERIMENT")
    print("=" * 105)
    print(f"Trace length: {len(trace)} branches")
    print("Transitions: Taken -> Not Taken -> Alternating -> Taken")
    print()

    print(
        f"{'Predictor':<23}"
        f"{'Accuracy':>11}"
        f"{'Errors':>9}"
        f"{'Switches':>11}"
        f"{'10-branch errors (%)':>23}"
        f"{'25-branch errors (%)':>23}"
    )
    print("-" * 105)

    for name, factory in create_predictors().items():
        result = evaluate_transition(factory, trace, phase_length)
        rates = result["transition_error_rates"]

        ten_branch = ", ".join(
            f"{value:.1f}" for value in rates[10]
        )
        twenty_five_branch = ", ".join(
            f"{value:.1f}" for value in rates[25]
        )

        print(
            f"{name:<23}"
            f"{result['accuracy']:>10.2f}%"
            f"{result['total_errors']:>9}"
            f"{result['switches']:>11}"
            f"{ten_branch:>23}"
            f"{twenty_five_branch:>23}"
        )

    print("\nTransition error rates are percentages, one value per transition.")


if __name__ == "__main__":
    main()
