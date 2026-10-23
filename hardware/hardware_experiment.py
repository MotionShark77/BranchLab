import argparse
import json
import time
from pathlib import Path

from hardware.serial_client import BranchLabSerialClient


def generate_trace(workload, length, seed):
    import random

    rng = random.Random(seed)

    if workload == "taken":
        return [1] * length

    if workload == "not_taken":
        return [0] * length

    if workload == "alternating":
        return [i % 2 for i in range(length)]

    if workload == "loop":
        return [1] * 9 + [0] if length == 10 else [
            0 if (i + 1) % 10 == 0 else 1
            for i in range(length)
        ]

    if workload == "random":
        return [rng.randint(0, 1) for _ in range(length)]

    if workload == "changing_bias":
        return [
            1 if i < length // 2 else 0
            for i in range(length)
        ]

    raise ValueError(f"Unknown workload: {workload}")


def run_experiment(client, outcomes, predictor="two_bit"):
    client.reset(predictor)

    errors = 0
    records = []

    for index, actual in enumerate(outcomes):
        result = client.predict()
        prediction = result["prediction"]

        # The actual outcome is sent only after the prediction.
        update = client.update(actual)

        correct = prediction == actual
        errors += int(not correct)

        records.append({
            "index": index,
            "prediction": prediction,
            "actual": actual,
            "correct": correct,
            "state_before_update": result["state"],
            "state_after_update": update["state"],
        })

    total = len(outcomes)

    return {
        "predictor": predictor,
        "total_predictions": total,
        "errors": errors,
        "accuracy_percent": (
            100.0 * (total - errors) / total if total else 0.0
        ),
        "records": records,
    }


def main():
    parser = argparse.ArgumentParser(
        description="Run a BranchLab experiment on an Arduino Uno."
    )
    parser.add_argument("--port", required=True)
    parser.add_argument(
        "--workload",
        choices=[
            "taken",
            "not_taken",
            "alternating",
            "loop",
            "random",
            "changing_bias",
        ],
        default="alternating",
    )
    parser.add_argument(
        "--predictor",
        choices=["two_bit", "perceptron", "adaptive", "hysteresis", "meta"],
        default="two_bit",
    )
    parser.add_argument("--length", type=int, default=100)
    parser.add_argument("--seed", type=int, default=42)
    parser.add_argument("--output", default="hardware/results.json")
    args = parser.parse_args()

    if args.length < 1:
        parser.error("--length must be at least 1")

    outcomes = generate_trace(args.workload, args.length, args.seed)

    with BranchLabSerialClient(args.port) as client:
        print(client.ping())
        result = run_experiment(client, outcomes, args.predictor)
        print(json.dumps({
            key: value
            for key, value in result.items()
            if key != "records"
        }, indent=2))

    result["workload"] = args.workload
    result["seed"] = args.seed

    output = Path(args.output)
    output.parent.mkdir(parents=True, exist_ok=True)
    output.write_text(json.dumps(result, indent=2) + "\n")

    print(f"Detailed results saved to {output}")


if __name__ == "__main__":
    main()
