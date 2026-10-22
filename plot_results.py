import matplotlib.pyplot as plt


def plot_accuracy(results, filename="branch_accuracy.png"):
    if not results:
        raise ValueError("No benchmark results to plot")

    workloads = list(results.keys())
    accuracies = [
        result["accuracy"]
        for result in results.values()
    ]

    fig, ax = plt.subplots(figsize=(10, 6))
    fig.subplots_adjust(top=0.85)

    bars = ax.bar(workloads, accuracies)

    ax.set_title("Branch Predictor Accuracy by Workload")
    ax.set_xlabel("Workload")
    ax.set_ylabel("Prediction Accuracy (%)")

    ax.set_ylim(0, 110)

    ax.bar_label(
        bars,
        labels=[f"{value:.1f}%" for value in accuracies],
        padding=3
    )

    ax.grid(axis="y", linestyle="--", alpha=0.4)
    ax.set_axisbelow(True)

    plt.xticks(rotation=20, ha="right")
    plt.tight_layout()

    fig.savefig(filename, dpi=150)
    plt.close(fig)

    return filename
