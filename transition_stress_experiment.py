from predictors import TwoBitPredictor
from perceptron import PerceptronPredictor
from adaptive_predictor import AdaptivePredictor
from hysteresis_predictor import HysteresisPredictor


def create_workload(phase_length=100):
    if phase_length < 1:
        raise ValueError("phase_length must be positive")

    phases = [
        ("Always Taken", [1] * phase_length),
        ("Always Not Taken", [0] * phase_length),
        ("Alternating", [i % 2 for i in range(phase_length)]),
        ("Mostly Taken", [1 if i % 5 else 0
                          for i in range(phase_length)]),
        ("Mostly Not Taken", [0 if i % 5 else 1
                              for i in range(phase_length)]),
    ]

    return phases


def evaluate(factory, phases):
    predictor = factory()

    total_errors = 0
    phase_results = []

    for phase_name, trace in phases:
        phase_errors = 0

        for actual in trace:
            prediction = predictor.predict()

            if prediction != actual:
                phase_errors += 1
                total_errors += 1

            predictor.update(actual)

        accuracy = 100 * (
            len(trace) - phase_errors
        ) / len(trace)

        phase_results.append(
            (phase_name, phase_errors, accuracy)
        )

    total_branches = sum(
        len(trace) for _, trace in phases
    )

    overall_accuracy = 100 * (
        total_branches - total_errors
    ) / total_branches

    return {
        "errors": total_errors,
        "accuracy": overall_accuracy,
        "phases": phase_results,
    }


def main():
    phases = create_workload()

    predictors = {
        "Two-Bit Counter": TwoBitPredictor,
        "Perceptron": PerceptronPredictor,
        "Adaptive Predictor": AdaptivePredictor,
        "Hysteresis Predictor": HysteresisPredictor,
    }

    print("\nTRANSITION STRESS EXPERIMENT")
    print("=" * 90)

    print(
        f"{'Predictor':<24}"
        f"{'Errors':>10}"
        f"{'Accuracy':>12}"
    )

    print("-" * 90)

    for name, factory in predictors.items():
        result = evaluate(factory, phases)

        print(
            f"{name:<24}"
            f"{result['errors']:>10}"
            f"{result['accuracy']:>11.2f}%"
        )

        for phase_name, errors, accuracy in result["phases"]:
            print(
                f"  {phase_name:<23}"
                f"Errors: {errors:>3}  "
                f"Accuracy: {accuracy:>6.2f}%"
            )

        print("-" * 90)


if __name__ == "__main__":
    main()
