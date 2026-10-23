from adaptive_predictor import AdaptivePredictor
from predictors import TwoBitPredictor
from perceptron import PerceptronPredictor


def make_transition_trace(phase_length=200):
    if phase_length < 8:
        raise ValueError("Phase length must be at least 8")

    phases = [
        [1] * phase_length,
        [0, 1] * (phase_length // 2),
        [0] * phase_length,
        [1] * phase_length,
    ]

    return phases


def evaluate_predictor(predictor, phases):
    phase_errors = []
    correct = 0
    total = 0
    recoveries_before = getattr(
        predictor, "recovery_count", 0
    )

    for phase in phases:
        errors = 0

        for actual in phase:
            prediction = predictor.predict()
            was_wrong = prediction != actual

            if was_wrong:
                errors += 1
            else:
                correct += 1

            predictor.update(actual)
            total += 1

        phase_errors.append(errors)

    recoveries = (
        getattr(predictor, "recovery_count", 0)
        - recoveries_before
    )

    return {
        "total": total,
        "correct": correct,
        "mispredictions": total - correct,
        "accuracy": 100 * correct / total,
        "phase_errors": phase_errors,
        "recoveries": recoveries,
    }


def run_transition_experiment(phase_length=200):
    phases = make_transition_trace(phase_length)

    factories = {
        "Two-Bit Counter": TwoBitPredictor,
        "Perceptron": PerceptronPredictor,
        "Adaptive Predictor": AdaptivePredictor,
    }

    results = {}

    for name, factory in factories.items():
        results[name] = evaluate_predictor(
            factory(), phases
        )

    return results


def print_transition_results(results):
    print("\nBRANCH TRANSITION EXPERIMENT")
    print("=" * 112)

    print(
        f"{'Predictor':<22}"
        f"{'Accuracy':>11}"
        f"{'Errors':>10}"
        f"{'Phase 1':>12}"
        f"{'Phase 2':>12}"
        f"{'Phase 3':>12}"
        f"{'Phase 4':>12}"
        f"{'Recoveries':>13}"
    )

    print("-" * 112)

    for name, result in results.items():
        phases = result["phase_errors"]

        print(
            f"{name:<22}"
            f"{result['accuracy']:>10.2f}%"
            f"{result['mispredictions']:>10}"
            f"{phases[0]:>12}"
            f"{phases[1]:>12}"
            f"{phases[2]:>12}"
            f"{phases[3]:>12}"
            f"{result['recoveries']:>13}"
        )


if __name__ == "__main__":
    results = run_transition_experiment()
    print_transition_results(results)
