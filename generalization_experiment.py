import random
from statistics import mean, pstdev

from predictors import TwoBitPredictor
from perceptron import PerceptronPredictor
from adaptive_predictor import AdaptivePredictor
from hysteresis_predictor import HysteresisPredictor
from meta_perceptron_predictor import MetaPerceptronPredictor


def generate_workloads(length, seed):
    rng = random.Random(seed)

    workloads = {}

    workloads["Always Taken"] = [1] * length
    workloads["Always Not Taken"] = [0] * length
    workloads["Alternating"] = [i % 2 for i in range(length)]

    # A loop-like workload: mostly taken, with periodic exits.
    loop = [1] * length
    for i in range(49, length, 50):
        loop[i] = 0
    workloads["Loop-like"] = loop

    # Independent random outcomes with probability 0.5.
    workloads["Random 50/50"] = [
        rng.randint(0, 1) for _ in range(length)
    ]

    # Changing branch bias: 90%, 20%, 70%, then 10% taken.
    changing_bias = []
    phases = [
        (0.90, length // 4),
        (0.20, length // 4),
        (0.70, length // 4),
        (0.10, length - 3 * (length // 4)),
    ]

    for probability, phase_length in phases:
        changing_bias.extend(
            int(rng.random() < probability)
            for _ in range(phase_length)
        )

    workloads["Changing Bias"] = changing_bias

    return workloads


def create_predictors():
    return {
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
            switch_margin=0.05,
            switch_cooldown=8,
        ),
    }


def evaluate(predictor, outcomes):
    errors = 0
    switches_before = getattr(predictor, "switch_count", 0)

    for actual in outcomes:
        prediction = predictor.predict()

        if prediction != actual:
            errors += 1

        predictor.update(actual)

    switches_after = getattr(predictor, "switch_count", 0)

    return {
        "errors": errors,
        "accuracy": 100 * (len(outcomes) - errors) / len(outcomes),
        "switches": switches_after - switches_before,
    }


def main():
    length = 1000
    seeds = range(10)

    results = {
        name: {workload: [] for workload in [
            "Always Taken",
            "Always Not Taken",
            "Alternating",
            "Loop-like",
            "Random 50/50",
            "Changing Bias",
        ]}
        for name in create_predictors()
    }

    for seed in seeds:
        workloads = generate_workloads(length, seed)

        for workload_name, outcomes in workloads.items():
            for predictor_name, factory in create_predictors().items():
                result = evaluate(factory(), outcomes)
                results[predictor_name][workload_name].append(result)

    print("\nGENERALIZATION EXPERIMENT")
    print("=" * 95)
    print(f"Outcomes per workload: {length}")
    print(f"Random seeds: {len(seeds)}")
    print()

    print(
        f"{'Predictor':<23}"
        f"{'Workload':<20}"
        f"{'Mean Accuracy':>16}"
        f"{'Std Dev':>12}"
        f"{'Mean Errors':>13}"
        f"{'Mean Switches':>15}"
    )
    print("-" * 99)

    for predictor_name, workload_results in results.items():
        for workload_name, trials in workload_results.items():
            accuracies = [trial["accuracy"] for trial in trials]
            errors = [trial["errors"] for trial in trials]
            switches = [trial["switches"] for trial in trials]

            print(
                f"{predictor_name:<23}"
                f"{workload_name:<20}"
                f"{mean(accuracies):>15.2f}%"
                f"{pstdev(accuracies):>11.2f}"
                f"{mean(errors):>13.1f}"
                f"{mean(switches):>15.2f}"
            )

        print("-" * 99)


if __name__ == "__main__":
    main()
