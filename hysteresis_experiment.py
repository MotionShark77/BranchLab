from predictors import TwoBitPredictor
from perceptron import PerceptronPredictor
from adaptive_predictor import AdaptivePredictor
from hysteresis_predictor import HysteresisPredictor
from meta_perceptron_predictor import MetaPerceptronPredictor

def create_phases(phase_length=200):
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
    initial_switches = getattr(predictor, "switch_count", 0)
    starting_switches = initial_switches
    branch_index = 0
    switch_events = []

    for phase_index, phase in enumerate(phases, start=1):
        errors = 0

        for actual in phase:
            branch_index += 1

            prediction = predictor.predict()

            if prediction != actual:
                errors += 1
                total_errors += 1

            result = predictor.update(actual)
            total_predictions += 1

            if isinstance(result, dict) and "switch_count" in result:
                current_switches = result["switch_count"]

                if current_switches > initial_switches:
                    switch_events.append({
                        "branch": branch_index,
                        "phase": phase_index,
                        "active_predictor": result["active_predictor"],
                    })
                    initial_switches = current_switches

        phase_errors.append(errors)

    switches = (
        getattr(predictor, "switch_count", 0) - starting_switches
    )

    accuracy = (
        100 * (total_predictions - total_errors) / total_predictions
        if total_predictions else 0.0
    )

    return {
        "accuracy": accuracy,
        "errors": total_errors,
        "phase_errors": phase_errors,
        "switches": switches,
        "switch_events": switch_events,
    }

def main():
    phases = create_phases()

    factories = {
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
         ),
    }

    print("\nFIVE-PREDICTOR TRANSITION COMPARISON")
    print("=" * 112)

    print(
        f"{'Predictor':<23}"
        f"{'Accuracy':>11}"
        f"{'Errors':>9}"
        f"{'Phase 1':>12}"
        f"{'Phase 2':>12}"
        f"{'Phase 3':>12}"
        f"{'Phase 4':>12}"
        f"{'Switches':>11}"
    )

    print("-" * 112)

    for name, factory in factories.items():
        result = evaluate(factory(), phases)
        phase_errors = result["phase_errors"]

        print(
            f"{name:<23}"
            f"{result['accuracy']:>10.2f}%"
            f"{result['errors']:>9}"
            f"{phase_errors[0]:>12}"
            f"{phase_errors[1]:>12}"
            f"{phase_errors[2]:>12}"
            f"{phase_errors[3]:>12}"
            f"{result['switches']:>11}"
        )
        if name == "Hysteresis Predictor":
            print("Switch events:", result["switch_events"])


if __name__ == "__main__":
    main()
