from predictors import TwoBitPredictor
from perceptron import PerceptronPredictor
from error_monitor import ErrorMonitor


class AdaptivePredictor:
    def __init__(
        self,
        window_size=8,
        error_threshold=4,
        history_length=8,
    ):
        self.primary = TwoBitPredictor()
        self.alternative = PerceptronPredictor(
            history_length=history_length
        )

        self.monitor = ErrorMonitor(
            window_size=window_size,
            error_threshold=error_threshold,
        )

        self.active_name = "Two-Bit Counter"
        self.recovery_count = 0
        self.total_predictions = 0

    @property
    def active(self):
        if self.active_name == "Two-Bit Counter":
            return self.primary

        return self.alternative

    def predict(self):
        return self.active.predict()

    def update(self, actual):
        if actual not in (0, 1):
            raise ValueError("Actual outcome must be 0 or 1")

        prediction = self.predict()
        was_wrong = prediction != actual

        # Update both predictors so the alternative learns
        # even before it becomes the active predictor.
        self.primary.update(actual)
        self.alternative.update(actual)

        self.total_predictions += 1

        triggered = self.monitor.update(was_wrong)

        if (
            triggered
            and self.active_name == "Two-Bit Counter"
        ):
            self.active_name = "Perceptron"
            self.recovery_count += 1

        return {
            "prediction": prediction,
            "actual": actual,
            "correct": not was_wrong,
            "active_predictor": self.active_name,
            "recovery_triggered": triggered,
        }
