from predictors import TwoBitPredictor

from workloads import (
    always_taken,
    always_not_taken,
    alternating,
    loop_like,
    random_workload,
)

from benchmark import benchmark_predictor, print_results
from plot_results import plot_accuracy


workloads = {
    "Always Taken": always_taken(20),
    "Always Not Taken": always_not_taken(20),
    "Alternating": alternating(20),
    "Loop-like": loop_like(4, 5),
    "Random": random_workload(20),
}

results = benchmark_predictor(
    TwoBitPredictor,
    workloads
)

print_results(results)

filename = plot_accuracy(results)

print(f"\nAccuracy graph saved to: {filename}")
