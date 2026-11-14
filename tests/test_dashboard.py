"""Unit tests for the Phase 6A terminal dashboard."""

from hardware.dashboard import (
    PREDICTORS,
    _accuracy_bar,
    _correct_mark,
    _pred_str,
    print_dashboard,
    render,
)


def test_pred_str():
    assert _pred_str(1).strip() == "TAKEN"
    assert _pred_str(0).strip() == "NOT TAKEN"
    assert _pred_str(None).strip() == "?"


def test_correct_mark():
    assert _correct_mark(1, 1) == "OK "
    assert _correct_mark(0, 0) == "OK "
    assert _correct_mark(1, 0) == "XX "
    assert _correct_mark(0, 1) == "XX "
    assert _correct_mark(None, 1) == "   "
    assert _correct_mark(1, None) == "   "


def test_accuracy_bar():
    bar_0 = _accuracy_bar(0.0)
    assert "[--------------------------]   0.0%" in bar_0
    bar_100 = _accuracy_bar(100.0)
    assert "[##########################] 100.0%" in bar_100
    bar_50 = _accuracy_bar(50.0)
    assert "50.0%" in bar_50


def test_render_empty():
    text = render({})
    assert "BranchLab Phase 6A — Five-Predictor Dashboard" in text
    assert "Perceptron          [SW]" in text
    assert "Three-bit FSM       [HW]" in text


def test_render_with_branch_and_stats():
    stats = {
        "branch_index": 4,
        "total_branches": 10,
        "actual": 1,
        "current": {
            "perceptron": 1,
            "adaptive": 0,
            "hysteresis": 1,
            "meta_perceptron": 1,
            "fsm": 0,
        },
        "fsm_state": 6,
        "total": 5,
        "errors": {
            "perceptron": 1,
            "adaptive": 2,
            "hysteresis": 1,
            "meta_perceptron": 0,
            "fsm": 2,
        },
        "accuracy": {
            "perceptron": 80.0,
            "adaptive": 60.0,
            "hysteresis": 80.0,
            "meta_perceptron": 100.0,
            "fsm": 60.0,
        },
    }
    text = render(stats)
    assert "Branch 5 / 10" in text
    assert "Actual outcome : TAKEN" in text
    assert "[physical IC read]" in text
    assert "Physical FSM state  t1t2t3 = 110  (integer 6)" in text
    assert "4/5" in text  # Perceptron correct count: 5 - 1 = 4
    assert "Overall average accuracy : 76.0%" in text


def test_print_dashboard(capsys):
    stats = {"total": 1, "errors": {}, "accuracy": {}}
    print_dashboard(stats, clear=False)
    captured = capsys.readouterr()
    assert "BranchLab Phase 6A" in captured.out
