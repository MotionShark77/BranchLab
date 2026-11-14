"""PNG charts for backend.comparison results (matplotlib, software results)."""

from pathlib import Path

import matplotlib

matplotlib.use("Agg")  # file output only; no display needed
import matplotlib.pyplot as plt  # noqa: E402

from backend.comparison import DISPLAY_NAMES, overall_summary  # noqa: E402

# Okabe-Ito colour-blind-safe palette, fixed per predictor.
COLORS = {
    "perceptron": "#0072B2",
    "adaptive": "#E69F00",
    "hysteresis": "#009E73",
    "meta_perceptron": "#CC79A7",
    "three_bit_fsm": "#56B4E9",
    "two_bit": "#999999",
}
FOOTNOTE = (
    "Software simulation. Three-bit FSM = Python reference model, "
    "not a physical IC measurement."
)


def _style(predictor):
    return {
        "color": COLORS.get(predictor, "#444444"),
        "hatch": "//" if predictor == "three_bit_fsm" else None,
        "edgecolor": "black",
        "linewidth": 0.6,
    }


def _predictors(results):
    return list(results["metadata"]["predictors"])


def _workloads(results):
    return list(results["metadata"]["workloads"])


def _lookup(results):
    return {(r["workload"], r["predictor"]): r for r in results["rows"]}


def _finish(fig, path):
    fig.text(0.5, 0.005, FOOTNOTE, ha="center", va="bottom", fontsize=9, style="italic")
    fig.tight_layout(rect=(0, 0.03, 1, 1))
    fig.savefig(path, dpi=150)
    plt.close(fig)
    return Path(path)


def _grouped(results, key, ylabel, title, path):
    data = _lookup(results)
    predictors, workloads = _predictors(results), _workloads(results)
    width = 0.8 / len(predictors)

    fig, ax = plt.subplots(figsize=(14, 6.5))
    for i, predictor in enumerate(predictors):
        xs = [w + (i - (len(predictors) - 1) / 2) * width for w in range(len(workloads))]
        ys = [data[(w, predictor)][key] for w in workloads]
        ax.bar(xs, ys, width, label=DISPLAY_NAMES.get(predictor, predictor), **_style(predictor))

    ax.set_xticks(range(len(workloads)))
    ax.set_xticklabels([w.replace("_", "\n") for w in workloads], fontsize=10)
    ax.set_ylim(0, 100)
    ax.set_ylabel(ylabel, fontsize=12)
    ax.set_xlabel("Workload", fontsize=12)
    ax.set_title(title, fontsize=14, fontweight="bold")
    ax.grid(axis="y", alpha=0.3)
    ax.set_axisbelow(True)
    ax.legend(loc="upper center", bbox_to_anchor=(0.5, -0.17), ncol=len(predictors), fontsize=10)
    return _finish(fig, path)


def plot_overall_accuracy(results, path):
    summary = overall_summary(results)
    predictors = _predictors(results)
    values = [summary[p]["accuracy_percent"] for p in predictors]

    fig, ax = plt.subplots(figsize=(10, 6))
    bars = ax.bar(range(len(predictors)), values, edgecolor="black", linewidth=0.6)
    for bar, predictor in zip(bars, predictors):
        style = _style(predictor)
        bar.set_facecolor(style["color"])
        if style["hatch"]:
            bar.set_hatch(style["hatch"])
    for bar, value in zip(bars, values):
        ax.text(bar.get_x() + bar.get_width() / 2, value + 1, f"{value:.1f}%", ha="center", fontsize=11)

    ax.set_xticks(range(len(predictors)))
    ax.set_xticklabels([DISPLAY_NAMES.get(p, p).replace(" (", "\n(") for p in predictors], fontsize=10)
    ax.set_ylim(0, 105)
    ax.set_ylabel("Accuracy (%), pooled over all workloads", fontsize=12)
    ax.set_xlabel("Predictor", fontsize=12)
    ax.set_title("Overall Predictor Accuracy", fontsize=14, fontweight="bold")
    ax.grid(axis="y", alpha=0.3)
    ax.set_axisbelow(True)
    return _finish(fig, path)


def plot_accuracy_by_workload(results, path):
    return _grouped(results, "accuracy_percent", "Accuracy (%)",
                    "Prediction Accuracy by Workload", path)


def plot_misprediction_rate(results, path):
    return _grouped(results, "misprediction_percent", "Misprediction rate (%)",
                    "Misprediction Rate by Workload", path)


def plot_workload_panels(results, path):
    """One small bar chart per workload (workload-specific performance)."""
    data = _lookup(results)
    predictors, workloads = _predictors(results), _workloads(results)
    cols = 3
    rows = -(-len(workloads) // cols)

    fig, axes = plt.subplots(rows, cols, figsize=(15, 4.2 * rows), squeeze=False)
    for index, workload in enumerate(workloads):
        ax = axes[index // cols][index % cols]
        for i, predictor in enumerate(predictors):
            value = data[(workload, predictor)]["accuracy_percent"]
            ax.bar(i, value, **_style(predictor))
            ax.text(i, value + 1.5, f"{value:.0f}", ha="center", fontsize=9)
        ax.set_ylim(0, 110)
        ax.set_title(workload.replace("_", " "), fontsize=12, fontweight="bold")
        ax.set_xticks([])
        ax.set_ylabel("Accuracy (%)")
        ax.grid(axis="y", alpha=0.3)
        ax.set_axisbelow(True)
    for index in range(len(workloads), rows * cols):
        axes[index // cols][index % cols].axis("off")

    handles = [
        plt.Rectangle((0, 0), 1, 1, label=DISPLAY_NAMES.get(p, p), facecolor=COLORS.get(p, "#444"),
                      hatch=_style(p)["hatch"], edgecolor="black", linewidth=0.6)
        for p in predictors
    ]
    fig.legend(handles=handles, loc="lower center", ncol=len(predictors), fontsize=10,
               bbox_to_anchor=(0.5, 0.03))
    fig.suptitle("Workload-Specific Predictor Accuracy", fontsize=15, fontweight="bold")
    fig.text(0.5, 0.005, FOOTNOTE, ha="center", va="bottom", fontsize=9, style="italic")
    fig.tight_layout(rect=(0, 0.08, 1, 0.96))
    fig.savefig(path, dpi=150)
    plt.close(fig)
    return Path(path)


def save_all_plots(results, directory):
    directory = Path(directory)
    directory.mkdir(parents=True, exist_ok=True)
    return [
        plot_overall_accuracy(results, directory / "overall_accuracy.png"),
        plot_accuracy_by_workload(results, directory / "accuracy_by_workload.png"),
        plot_misprediction_rate(results, directory / "misprediction_rate_by_workload.png"),
        plot_workload_panels(results, directory / "workload_panels.png"),
    ]
