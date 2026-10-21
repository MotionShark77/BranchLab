from predictors import TwoBitPredictor
from simulator import simulate


def benchmark_predictor(predictor_factory, workloads):
    results = {}

    for name, trace in workloads.items():
        predictor = predictor_factory()
        results[name] = simulate(predictor, trace)

    return results


def print_results(results):
    print("\nBRANCH PREDICTION BENCHMARK")
    print("=" * 75)

    print(
        f"{'Workload':<20}"
        f"{'Branches':>10}"
        f"{'Correct':>10}"
        f"{'Errors':>10}"
        f"{'Accuracy':>12}"
    )

    print("-" * 75)

    for name, result in results.items():
        print(
            f"{name:<20}"
            f"{result['total']:>10}"
            f"{result['correct']:>10}"
            f"{result['mispredictions']:>10}"
            f"{result['accuracy']:>11.2f}%"
        )
