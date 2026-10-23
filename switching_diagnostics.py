from hysteresis_predictor import HysteresisPredictor


def run_diagnostics():
    predictor = HysteresisPredictor(
        window_size=16,
        switch_margin=0.15,
        minimum_samples=8,
    )

    # Four phases with different branch behavior.
    phases = [
        ("Phase 1: Taken", [1] * 100),
        ("Phase 2: Alternating", [0, 1] * 50),
        ("Phase 3: Not Taken", [0] * 100),
        ("Phase 4: Taken", [1] * 100),
    ]

    total_predictions = 0
    total_errors = 0
    total_switches = 0

    print("\nHYSTERESIS SWITCHING DIAGNOSTICS")
    print("=" * 85)

    for phase_name, trace in phases:
        phase_errors = 0
        phase_switches = 0

        for actual in trace:
            active_before = predictor.active_name

            prediction = predictor.predict()
            correct = prediction == actual

            result = predictor.update(actual)

            active_after = result["active_predictor"]
            switched = active_before != active_after

            if not correct:
                phase_errors += 1
                total_errors += 1

            if switched:
                phase_switches += 1
                total_switches += 1

            total_predictions += 1

            if switched:
                primary_rate = (
                    sum(predictor.primary_errors)
                    / len(predictor.primary_errors)
                )

                alternative_rate = (
                    sum(predictor.alternative_errors)
                    / len(predictor.alternative_errors)
                )

                print(
                    f"Branch {total_predictions}: "
                    f"{active_before} -> {active_after} | "
                    f"Primary error rate: {primary_rate:.2%} | "
                    f"Perceptron error rate: {alternative_rate:.2%}"
                )

        accuracy = (
            100 * (len(trace) - phase_errors) / len(trace)
        )

        print(f"\n{phase_name}")
        print(f"Branches: {len(trace)}")
        print(f"Errors: {phase_errors}")
        print(f"Accuracy: {accuracy:.2f}%")
        print(f"Switches: {phase_switches}")
        print("-" * 85)

    overall_accuracy = (
        100 * (total_predictions - total_errors)
        / total_predictions
    )

    print("\nOVERALL RESULTS")
    print(f"Total branches: {total_predictions}")
    print(f"Total errors: {total_errors}")
    print(f"Overall accuracy: {overall_accuracy:.2f}%")
    print(f"Total switches: {total_switches}")


if __name__ == "__main__":
    run_diagnostics()
