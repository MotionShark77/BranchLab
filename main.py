from pipeline_report import (
    generate_pipeline_report,
    print_pipeline_report,
)
from experiment import (
    compare_random_experiments,
    print_experiment_results,
)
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
from adaptive_predictor import AdaptivePredictor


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
    "Adaptive Predictor": AdaptivePredictor,
    "Hysteresis Predictor": lambda: HysteresisPredictor(
        window_size=16,
        switch_margin=0.15,
        minimum_samples=4,
    ),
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

experiment_results = compare_random_experiments(
    seeds=range(1, 21),
    trace_length=10000,
)

print_experiment_results(experiment_results)

pipeline_report = generate_pipeline_report(
    all_results,
    instructions_per_branch=10,
    base_cpi=1.0,
    misprediction_penalty=3,
)

print_pipeline_report(pipeline_report)
