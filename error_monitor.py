from collections import deque


class ErrorMonitor:
    def __init__(self, window_size=8, error_threshold=4):
        if window_size < 1:
            raise ValueError("Window size must be positive")

        if not 1 <= error_threshold <= window_size:
            raise ValueError(
                "Error threshold must be between 1 and window size"
            )

        self.window_size = window_size
        self.error_threshold = error_threshold

        self.errors = deque(maxlen=window_size)

    def update(self, was_wrong):
        if not isinstance(was_wrong, bool):
            raise ValueError("Prediction error must be a boolean")

        self.errors.append(int(was_wrong))

        return self.change_detected()

    def change_detected(self):
        if len(self.errors) < self.window_size:
            return False

        return sum(self.errors) >= self.error_threshold

    @property
    def error_rate(self):
        if not self.errors:
            return 0.0

        return sum(self.errors) / len(self.errors)

    @property
    def error_count(self):
        return sum(self.errors)

    def reset(self):
        self.errors.clear()
