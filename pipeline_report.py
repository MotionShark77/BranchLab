from pipeline import estimate_pipeline_performance


def generate_pipeline_report(
    all_results,
    instructions_per_branch=10,
    base_cpi=1.0,
    misprediction_penalty=3,
):
    if instructions_per_branch < 1:
        raise ValueError("Instructions per branch must be positive")

    report = {}

    for predictor_name, workloads in all_results.items():
        report[predictor_name] = {}

        for workload_name, result in workloads.items():
            branch_count = result["total"]
            mispredictions = result["mispredictions"]

            if branch_count == 0:
                report[predictor_name][workload_name] = None
                continue

            total_instructions = (
                branch_count * instructions_per_branch
            )

            metrics = estimate_pipeline_performance(
                total_instructions=total_instructions,
                branch_count=branch_count,
                mispredictions=mispredictions,
                base_cpi=base_cpi,
                misprediction_penalty=misprediction_penalty,
            )

            report[predictor_name][workload_name] = metrics

    return report


def print_pipeline_report(report):
    print("\nPIPELINE PERFORMANCE ESTIMATES")
    print("=" * 105)

    print(
        f"{'Predictor':<20}"
        f"{'Workload':<18}"
        f"{'Mispredictions':>16}"
        f"{'Penalty Cycles':>17}"
        f"{'Total Cycles':>16}"
        f"{'Effective CPI':>16}"
    )

    print("-" * 105)

    for predictor_name, workloads in report.items():
        for workload_name, result in workloads.items():
            if result is None:
                continue

            print(
                f"{predictor_name:<20}"
                f"{workload_name:<18}"
                f"{result['mispredictions']:>16}"
                f"{result['penalty_cycles']:>17.0f}"
                f"{result['total_cycles']:>16.0f}"
                f"{result['effective_cpi']:>16.4f}"
            )
