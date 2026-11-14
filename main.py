"""BranchLab software simulation.

Runs the 2-bit saturating-counter predictor over the project workloads and
prints every branch (state, prediction, outcome), then compares both
predictors using the benchmark engine.

Run from the project root:

    python main.py
"""

from backend.benchmark import export_csv, print_results, run_benchmarks
from backend.simulator import BranchSimulator
from backend.workloads import (
    alternating_workload,
    loop_workload,
    mostly_not_taken_workload,
    nested_loop_workload,
)

WORKLOADS = {
    "Loop": loop_workload(),
    "Alternating": alternating_workload(),
    "Mostly Not Taken": mostly_not_taken_workload(),
    "Nested Loop": nested_loop_workload(),
}


def label(value):
    return "T" if value == 1 else "N"


def print_simulation(name, trace):
    simulator = BranchSimulator()
    results = simulator.run(trace)

    print(f"\n{name}")
    print("-" * 62)
    print(
        f"{'#':>3}  {'Before':<7}{'Predict':<9}{'Actual':<8}"
        f"{'Result':<9}{'After':<7}{'Penalty':>7}"
    )

    for record in results["history"]:
        print(
            f"{record['branch_number']:>3}  "
            f"{record['state_before']:<7}"
            f"{label(record['prediction']):<9}"
            f"{label(record['actual_outcome']):<8}"
            f"{'hit' if record['correct'] else 'MISS':<9}"
            f"{record['state_after']:<7}"
            f"{record['penalty_cycles']:>7}"
        )

    print(
        f"Accuracy {results['accuracy']:.2f}%  |  "
        f"Mispredictions {results['mispredictions']}/"
        f"{results['total_branches']}  |  "
        f"Estimated penalty {results['estimated_penalty_cycles']} cycles"
    )


def main():
    print("BRANCHLAB: 2-BIT PREDICTOR SIMULATION  (T = taken, N = not taken)")
    print("=" * 62)

    for name, trace in WORKLOADS.items():
        print_simulation(name, trace)

    results = run_benchmarks()
    print_results(results)

    output_path = export_csv(results)
    print(f"\nCSV exported to: {output_path}")


if __name__ == "__main__":
    main()
