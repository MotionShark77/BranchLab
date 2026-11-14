"""Terminal dashboard for the BranchLab Phase 6A five-predictor experiment.

Displays predictions, accuracy statistics and the physical FSM state.
No third-party dependencies (stdlib only).

Usage::
    from hardware.dashboard import print_dashboard, render
    print_dashboard(stats)

``stats`` dict keys (all optional):
  branch_index    int        0-based current branch index
  total_branches  int        total branches in experiment
  actual          0|1|None   current branch outcome
  current         dict       predictions keyed by predictor key
  fsm_state       int|None   current FSM state integer (0/4/6/7)
  total           int        branches processed so far
  errors          dict       error counts keyed by predictor key
  accuracy        dict       accuracy % keyed by predictor key
"""

_BAR_WIDTH = 26

# Ordered list of (key, display_label, is_hardware)
PREDICTORS = [
    ("perceptron",      "Perceptron          [SW]", False),
    ("adaptive",        "Adaptive            [SW]", False),
    ("hysteresis",      "Hysteresis          [SW]", False),
    ("meta_perceptron", "Meta-Perceptron     [SW]", False),
    ("fsm",             "Three-bit FSM       [HW]", True),
]


def _accuracy_bar(pct: float) -> str:
    filled = max(0, min(_BAR_WIDTH, round(_BAR_WIDTH * pct / 100)))
    return "[" + "#" * filled + "-" * (_BAR_WIDTH - filled) + f"] {pct:5.1f}%"


def _pred_str(val) -> str:
    if val == 1:
        return "TAKEN    "
    if val == 0:
        return "NOT TAKEN"
    return "?        "


def _correct_mark(pred, actual) -> str:
    if actual is None or pred is None:
        return "   "
    return "OK " if pred == actual else "XX "


def render(stats: dict) -> str:
    """Return the dashboard as a multi-line string."""
    sep = "=" * 64
    lines = [
        sep,
        "  BranchLab Phase 6A — Five-Predictor Dashboard",
    ]

    bi = stats.get("branch_index")
    tb = stats.get("total_branches")
    if bi is not None and tb is not None:
        lines.append(f"  Branch {bi + 1} / {tb}")
    lines.append(sep)

    # Current branch section.
    actual  = stats.get("actual")
    current = stats.get("current", {})
    if actual is not None or current:
        lines.append(f"\n  Actual outcome : {_pred_str(actual)}")
        lines.append("")
        lines.append(f"  {'Predictor':<30} {'Prediction':<12} Result")
        lines.append("  " + "-" * 55)
        for key, label, is_hw in PREDICTORS:
            pred = current.get(key)
            mark = _correct_mark(pred, actual)
            tag  = "[physical IC read]" if is_hw else "                  "
            lines.append(f"  {label:<30} {_pred_str(pred):<12} {mark} {tag}")

        fsm_state = stats.get("fsm_state")
        if fsm_state is not None:
            # Map integer back to bit string for readability.
            bits = format(fsm_state, "03b") if isinstance(fsm_state, int) else str(fsm_state)
            lines.append(f"\n  Physical FSM state  t1t2t3 = {bits}  (integer {fsm_state})")

    # Accuracy summary.
    lines.append("")
    lines.append("  Accuracy")
    lines.append("  " + "-" * 62)
    total  = stats.get("total", 0)
    errs   = stats.get("errors", {})
    accs   = stats.get("accuracy", {})
    for key, label, _ in PREDICTORS:
        acc     = accs.get(key, 0.0)
        correct = total - errs.get(key, 0)
        lines.append(
            f"  {label:<30} {_accuracy_bar(acc)}  {correct}/{total}"
        )

    # Overall average.
    if accs:
        overall = sum(accs.get(k, 0.0) for k, _, _ in PREDICTORS) / len(PREDICTORS)
        lines.append("")
        lines.append(sep)
        lines.append(f"  Overall average accuracy : {overall:.1f}%")
    lines.append(sep)
    lines.append("")
    return "\n".join(lines)


def print_dashboard(stats: dict, clear: bool = False) -> None:
    """Print the dashboard to stdout, optionally clearing the screen first."""
    if clear:
        print("\033[H\033[J", end="", flush=True)
    print(render(stats), flush=True)
