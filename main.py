from predictors import TwoBitPredictor
from perceptron import PerceptronPredictor

from workloads import (
    always_taken,
    always_not_taken,
    alternating,
    loop_like,
    random_workload,
)

from benchmark import benchmark_predictor, print_results
from plot_results import plot_accuracy
from comparison import plot_comparison


workloads = {
    "Always Taken": always_taken(1000),
    "Always Not Taken": always_not_taken(1000),
    "Alternating": alternating(1000),
    "Loop-like": loop_like(4, 250),
    "Random": random_workload(1000),
}

predictors = {
    "Two-Bit Counter": TwoBitPredictor,
    "Perceptron": PerceptronPredictor,
}

all_results = {}

for name, predictor_factory in predictors.items():
    results = benchmark_predictor(
        predictor_factory,
        workloads
    )

    all_results[name] = results

    print(f"\n{'=' * 75}")
    print(name)
    print("=" * 75)

    print_results(results)

for name, results in all_results.items():
    filename = name.lower().replace(" ", "_") + "_accuracy.png"
    plot_accuracy(results, filename)
    print(f"Graph saved: {filename}")

comparison_file = plot_comparison(all_results)

print(f"\nComparison graph saved: {comparison_file}")
