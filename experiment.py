from statistics import mean, pstdev

from predictors import TwoBitPredictor
from perceptron import PerceptronPredictor
from simulator import simulate
from workloads import random_workload


def run_random_experiments(
    predictor_factory,
    seeds,
    trace_length=10000
):
    if trace_length < 1:
        raise ValueError("Trace length must be positive")

    seeds = list(seeds)

    if not seeds:
        raise ValueError("At least one seed is required")

    accuracies = []

    for seed in seeds:
        trace = random_workload(trace_length, seed=seed)

        predictor = predictor_factory()
        results = simulate(predictor, trace)

        accuracies.append(results["accuracy"])

    return {
        "trials": len(accuracies),
        "mean_accuracy": mean(accuracies),
        "std_accuracy": pstdev(accuracies),
        "min_accuracy": min(accuracies),
        "max_accuracy": max(accuracies),
        "accuracies": accuracies,
    }


def compare_random_experiments(
    seeds,
    trace_length=10000
):
    predictors = {
        "Two-Bit Counter": TwoBitPredictor,
        "Perceptron": PerceptronPredictor,
    }

    results = {}

    for name, predictor_factory in predictors.items():
        results[name] = run_random_experiments(
            predictor_factory,
            seeds,
            trace_length
        )

    return results


def print_experiment_results(results):
    print("\nMULTI-RUN RANDOM WORKLOAD EXPERIMENT")
    print("=" * 85)

    print(
        f"{'Predictor':<22}"
        f"{'Trials':>8}"
        f"{'Mean':>12}"
        f"{'Std Dev':>12}"
        f"{'Minimum':>12}"
        f"{'Maximum':>12}"
    )

    print("-" * 85)

    for name, result in results.items():
        print(
            f"{name:<22}"
            f"{result['trials']:>8}"
            f"{result['mean_accuracy']:>11.2f}%"
            f"{result['std_accuracy']:>11.2f}"
            f"{result['min_accuracy']:>11.2f}%"
            f"{result['max_accuracy']:>11.2f}%"
        )
