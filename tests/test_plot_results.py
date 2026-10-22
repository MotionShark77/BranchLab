import pytest

from plot_results import plot_accuracy


def test_plot_accuracy_creates_file(tmp_path):
    results = {
        "Always Taken": {
            "accuracy": 90.0
        },
        "Alternating": {
            "accuracy": 50.0
        },
    }

    filename = tmp_path / "accuracy.png"

    returned_filename = plot_accuracy(
        results,
        str(filename)
    )

    assert filename.exists()
    assert filename.stat().st_size > 0
    assert returned_filename == str(filename)


def test_plot_accuracy_rejects_empty_results():
    with pytest.raises(ValueError):
        plot_accuracy({})
