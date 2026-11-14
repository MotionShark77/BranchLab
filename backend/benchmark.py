import csv
from pathlib import Path

from backend.predictors import TwoBitPredictor
from backend.perceptron import PerceptronPredictor
from backend.workloads import (
    loop_workload,
    alternating_workload,
    mostly_not_taken_workload,
    nested_loop_workload,
)


def evaluate_two_bit(trace, penalty=3):
    predictor = TwoBitPredictor(initial_state=0)

    correct = 0
    history = []

    for actual in trace:
        state_before = predictor.state_bits
        prediction = predictor.prediction
        is_correct = prediction == actual

        if is_correct:
            correct += 1

        predictor.update(actual)

        history.append({
            "state_before": state_before,
            "prediction": prediction,
            "actual": actual,
            "correct": is_correct,
            "state_after": predictor.state_bits,
        })

    total = len(trace)
    misses = total - correct

    return {
        "total": total,
        "correct": correct,
        "mispredictions": misses,
        "accuracy": correct / total * 100 if total else 0.0,
        "penalty_cycles": misses * penalty,
        "history": history,
    }


def evaluate_perceptron(trace, penalty=3):
    predictor = PerceptronPredictor()

    correct = 0
    history = []

    for actual in trace:
        prediction = predictor.prediction
        score = predictor.score()
        is_correct = prediction == actual

        if is_correct:
            correct += 1

        history.append({
            "score": score,
            "prediction": prediction,
            "actual": actual,
            "correct": is_correct,
        })

        predictor.update(actual)

    total = len(trace)
    misses = total - correct

    return {
        "total": total,
        "correct": correct,
        "mispredictions": misses,
        "accuracy": correct / total * 100 if total else 0.0,
        "penalty_cycles": misses * penalty,
        "history": history,
    }


def evaluate_predictor(predictor, trace, penalty=3):
    """Generic prediction-before-update evaluation for any predictor object
    exposing ``.prediction`` and ``.update(actual)`` (software results only)."""
    correct = 0

    for actual in trace:
        if predictor.prediction == actual:
            correct += 1
        predictor.update(actual)

    total = len(trace)
    misses = total - correct

    return {
        "total": total,
        "correct": correct,
        "mispredictions": misses,
        "accuracy": correct / total * 100 if total else 0.0,
        "penalty_cycles": misses * penalty,
    }


def run_benchmarks():
    workloads = {
        "Loop": loop_workload(),
        "Alternating": alternating_workload(),
        "Mostly Not Taken": mostly_not_taken_workload(),
        "Nested Loop": nested_loop_workload(),
    }

    results = []

    for name, trace in workloads.items():
        two_bit = evaluate_two_bit(trace)
        perceptron = evaluate_perceptron(trace)

        results.append({
            "workload": name,
            "branches": len(trace),
            "two_bit_accuracy": two_bit["accuracy"],
            "perceptron_accuracy": perceptron["accuracy"],
            "two_bit_mispredictions": two_bit["mispredictions"],
            "perceptron_mispredictions": perceptron["mispredictions"],
            "two_bit_penalty_cycles": two_bit["penalty_cycles"],
            "perceptron_penalty_cycles": perceptron["penalty_cycles"],
        })

    return results


def export_csv(results, filename="results/benchmark_results.csv"):
    path = Path(filename)
    path.parent.mkdir(parents=True, exist_ok=True)

    if not results:
        raise ValueError("Cannot export empty benchmark results.")

    with path.open("w", newline="", encoding="utf-8") as file:
        writer = csv.DictWriter(
            file,
            fieldnames=results[0].keys(),
        )
        writer.writeheader()
        writer.writerows(results)

    return path


def print_results(results):
    print("\nBRANCHLAB: PREDICTOR BENCHMARK")
    print("=" * 100)

    print(
        f"{'Workload':<20}"
        f"{'Branches':<12}"
        f"{'2-Bit Acc.':<15}"
        f"{'Perceptron Acc.':<20}"
        f"{'2-Bit Misses':<15}"
        f"{'Perc. Misses':<15}"
    )

    print("-" * 100)

    for row in results:
        print(
            f"{row['workload']:<20}"
            f"{row['branches']:<12}"
            f"{row['two_bit_accuracy']:<15.2f}"
            f"{row['perceptron_accuracy']:<20.2f}"
            f"{row['two_bit_mispredictions']:<15}"
            f"{row['perceptron_mispredictions']:<15}"
        )

    print("=" * 100)


if __name__ == "__main__":
    results = run_benchmarks()
    print_results(results)

    output_path = export_csv(results)

    print(f"\nCSV exported to: {output_path}")