from collections import deque

from predictors import TwoBitPredictor
from perceptron import PerceptronPredictor


class HysteresisPredictor:
    def __init__(
        self,
        window_size=16,
        switch_margin=0.15,
        minimum_samples=8,
    ):
        if window_size < 2:
            raise ValueError("window_size must be at least 2")

        if not 0 < switch_margin <= 1:
            raise ValueError("switch_margin must be in (0, 1]")

        if not 1 <= minimum_samples <= window_size:
            raise ValueError(
                "minimum_samples must be between 1 and window_size"
            )

        self.primary = TwoBitPredictor()
        self.alternative = PerceptronPredictor()

        self.window_size = window_size
        self.switch_margin = switch_margin
        self.minimum_samples = minimum_samples

        self.primary_errors = deque(maxlen=window_size)
        self.alternative_errors = deque(maxlen=window_size)

        self.active_name = "Two-Bit Counter"
        self.switch_count = 0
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

        primary_prediction = self.primary.predict()
        alternative_prediction = self.alternative.predict()

        primary_wrong = primary_prediction != actual
        alternative_wrong = alternative_prediction != actual

        self.primary_errors.append(int(primary_wrong))
        self.alternative_errors.append(int(alternative_wrong))

        # Both predictors learn from every branch outcome.
        self.primary.update(actual)
        self.alternative.update(actual)

        self.total_predictions += 1

        if (
            len(self.primary_errors) >= self.minimum_samples
            and len(self.alternative_errors) >= self.minimum_samples
        ):
            primary_rate = (
                sum(self.primary_errors) / len(self.primary_errors)
            )
            alternative_rate = (
                sum(self.alternative_errors)
                / len(self.alternative_errors)
            )

            if self.active_name == "Two-Bit Counter":
                # Switch only when the alternative has a clear advantage.
                if (
                    primary_rate - alternative_rate
                    >= self.switch_margin
                ):
                    self.active_name = "Perceptron"
                    self.switch_count += 1

            else:
                # Use a stronger evidence threshold to switch back.
                if (
                    alternative_rate - primary_rate
                    >= self.switch_margin * 1.5
                ):
                    self.active_name = "Two-Bit Counter"
                    self.switch_count += 1

        return {
            "active_predictor": self.active_name,
            "primary_prediction": primary_prediction,
            "alternative_prediction": alternative_prediction,
            "primary_wrong": primary_wrong,
            "alternative_wrong": alternative_wrong,
            "switch_count": self.switch_count,
        }
