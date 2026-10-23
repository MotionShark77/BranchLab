
import pytest

from error_monitor import ErrorMonitor


def test_monitor_does_not_trigger_before_window_is_full():
    monitor = ErrorMonitor(window_size=8, error_threshold=4)

    for _ in range(7):
        assert monitor.update(True) is False


def test_monitor_triggers_at_error_threshold():
    monitor = ErrorMonitor(window_size=8, error_threshold=4)

    for _ in range(4):
        monitor.update(True)

    for _ in range(3):
        monitor.update(False)

    assert monitor.update(True) is True
    assert monitor.error_count == 5

def test_monitor_does_not_trigger_below_threshold():
    monitor = ErrorMonitor(window_size=8, error_threshold=4)

    for _ in range(8):
        monitor.update(False)

    assert monitor.change_detected() is False


def test_monitor_sliding_window_discards_old_errors():
    monitor = ErrorMonitor(window_size=4, error_threshold=3)

    monitor.update(True)
    monitor.update(True)
    monitor.update(True)
    monitor.update(False)

    assert monitor.change_detected() is True

    monitor.update(False)

    assert monitor.error_count == 2
    assert monitor.change_detected() is False

def test_error_rate():
    monitor = ErrorMonitor(window_size=4, error_threshold=3)

    monitor.update(False)
    monitor.update(True)
    monitor.update(False)
    monitor.update(True)

    assert monitor.error_rate == 0.5


def test_reset_clears_error_history():
    monitor = ErrorMonitor(window_size=4, error_threshold=2)

    monitor.update(False)
    monitor.update(False)

    monitor.reset()

    assert monitor.error_count == 0
    assert monitor.error_rate == 0.0
    assert monitor.change_detected() is False


def test_invalid_window_size():
    with pytest.raises(ValueError):
        ErrorMonitor(window_size=0)


def test_invalid_error_threshold():
    with pytest.raises(ValueError):
        ErrorMonitor(window_size=4, error_threshold=5)


def test_rejects_non_boolean_error():
    monitor = ErrorMonitor()

    with pytest.raises(ValueError):
        monitor.update(1)
