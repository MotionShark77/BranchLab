import pytest

from comparison import plot_comparison


def test_comparison_creates_file(tmp_path):
    results = {
        "Two-Bit Counter": {
            "Alternating": {"accuracy": 50.0},
            "Always Taken": {"accuracy": 90.0},
        },
        "Perceptron": {
            "Alternating": {"accuracy": 99.0},
            "Always Taken": {"accuracy": 99.0},
        },
    }

    filename = tmp_path / "comparison.png"

    returned = plot_comparison(results, str(filename))

    assert filename.exists()
    assert filename.stat().st_size > 0
    assert returned == str(filename)


def test_comparison_rejects_empty_results():
    with pytest.raises(ValueError):
        plot_comparison({})


def test_comparison_rejects_different_workloads():
    results = {
        "Two-Bit Counter": {
            "Alternating": {"accuracy": 50.0},
        },
        "Perceptron": {
            "Always Taken": {"accuracy": 99.0},
        },
    }

    with pytest.raises(ValueError):
        plot_comparison(results)
