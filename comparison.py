import matplotlib.pyplot as plt


def plot_comparison(all_results, filename="predictor_comparison.png"):
    if not all_results:
        raise ValueError("No predictor results provided")

    predictor_names = list(all_results.keys())

    workload_names = list(
        next(iter(all_results.values())).keys()
    )

    if any(
        list(results.keys()) != workload_names
        for results in all_results.values()
    ):
        raise ValueError("Predictors must have identical workloads")

    x = list(range(len(workload_names)))
    width = 0.8 / len(predictor_names)

    fig, ax = plt.subplots(figsize=(11, 6))

    for index, predictor_name in enumerate(predictor_names):
        accuracies = [
            all_results[predictor_name][workload]["accuracy"]
            for workload in workload_names
        ]

        positions = [
            position - 0.4 + width / 2 + index * width
            for position in x
        ]

        bars = ax.bar(
            positions,
            accuracies,
            width,
            label=predictor_name
        )

        ax.bar_label(
            bars,
            labels=[f"{value:.1f}%" for value in accuracies],
            padding=3,
            fontsize=8
        )

    ax.set_title("Branch Predictor Accuracy Comparison")
    ax.set_xlabel("Workload")
    ax.set_ylabel("Prediction Accuracy (%)")
    ax.set_xticks(x)
    ax.set_xticklabels(workload_names, rotation=20, ha="right")
    ax.set_ylim(0, 115)
    ax.legend()
    ax.grid(axis="y", linestyle="--", alpha=0.4)
    ax.set_axisbelow(True)

    fig.tight_layout()
    fig.savefig(filename, dpi=150)
    plt.close(fig)

    return filename
