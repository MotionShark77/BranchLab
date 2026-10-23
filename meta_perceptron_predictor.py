from collections import deque

from predictors import TwoBitPredictor
from perceptron import PerceptronPredictor


class MetaPerceptronPredictor:
    def __init__(
        self,
        window_size=16,
        minimum_samples=8,
        learning_rate=0.1,
        switch_margin=0.5,
        switch_cooldown=8,
    ):
        if window_size < 2:
            raise ValueError("window_size must be at least 2")

        if not 1 <= minimum_samples <= window_size:
            raise ValueError(
                "minimum_samples must be between 1 and window_size"
            )

        if learning_rate <= 0:
            raise ValueError("learning_rate must be positive")

        if switch_cooldown < 0:
            raise ValueError("switch_cooldown must be non-negative")

        if switch_margin < 0:
            raise ValueError("switch_margin must be non-negative")

        self.primary = TwoBitPredictor()
        self.alternative = PerceptronPredictor()

        self.window_size = window_size
        self.minimum_samples = minimum_samples
        self.learning_rate = learning_rate
        self.switch_margin = switch_margin
        self.switch_cooldown = switch_cooldown

        self.primary_errors = deque(maxlen=window_size)
        self.alternative_errors = deque(maxlen=window_size)
        self.outcome_changes = deque(maxlen=window_size)
        self.disagreements = deque(maxlen=window_size)

        self.weights = [0.0] * 6

        self.active_name = "Two-Bit Counter"
        self.switch_count = 0
        self.total_predictions = 0
        self.previous_outcome = None
        self.last_switch_prediction = 0

    @property
    def active(self):
        if self.active_name == "Two-Bit Counter":
            return self.primary
        return self.alternative

    def _features(self, primary_prediction, alternative_prediction):
        if self.primary_errors:
            primary_rate = (
                sum(self.primary_errors) / len(self.primary_errors)
            )
            alternative_rate = (
                sum(self.alternative_errors)
                / len(self.alternative_errors)
            )
        else:
            primary_rate = 0.0
            alternative_rate = 0.0

        change_rate = (
            sum(self.outcome_changes) / len(self.outcome_changes)
            if self.outcome_changes
            else 0.0
        )

        disagreement_rate = (
            sum(self.disagreements) / len(self.disagreements)
            if self.disagreements
            else 0.0
        )

        return [
            1.0,
            2 * primary_rate - 1,
            2 * alternative_rate - 1,
            2 * (primary_rate - alternative_rate),
            2 * change_rate - 1,
            2 * disagreement_rate - 1,
        ]

    def _score(self, features):
        return sum(
            weight * feature
            for weight, feature in zip(self.weights, features)
        )

    def predict(self):
        primary_prediction = self.primary.predict()
        alternative_prediction = self.alternative.predict()

        features = self._features(
            primary_prediction,
            alternative_prediction,
        )

        if self.total_predictions < self.minimum_samples:
            selected_name = "Two-Bit Counter"
        else:
            score = self._score(features)
            cooldown_elapsed = (
                self.total_predictions - self.last_switch_prediction
                >= self.switch_cooldown
            )

            if not cooldown_elapsed:
                selected_name = self.active_name
            elif self.active_name == "Two-Bit Counter":
                if score > self.switch_margin:
                    selected_name = "Perceptron"
                else:
                    selected_name = "Two-Bit Counter"
            else:
                if score < -self.switch_margin:
                    selected_name = "Two-Bit Counter"
                else:
                    selected_name = "Perceptron"

        if selected_name != self.active_name:
            self.switch_count += 1
            self.last_switch_prediction = self.total_predictions

        self.active_name = selected_name

        if selected_name == "Perceptron":
            return alternative_prediction

        return primary_prediction

    def update(self, actual):
        if actual not in (0, 1):
            raise ValueError("Actual outcome must be 0 or 1")

        primary_prediction = self.primary.predict()
        alternative_prediction = self.alternative.predict()

        features = self._features(
            primary_prediction,
            alternative_prediction,
        )

        primary_wrong = primary_prediction != actual
        alternative_wrong = alternative_prediction != actual

        # Train only when exactly one base predictor is correct.
        if primary_wrong != alternative_wrong:
            target = 1.0 if primary_wrong else -1.0
            score = self._score(features)

            if target * score <= 0:
                for i, feature in enumerate(features):
                    self.weights[i] += (
                        self.learning_rate * target * feature
                    )

        if self.previous_outcome is not None:
            self.outcome_changes.append(
                int(actual != self.previous_outcome)
            )

        self.previous_outcome = actual

        self.disagreements.append(
            int(primary_prediction != alternative_prediction)
        )

        self.primary_errors.append(int(primary_wrong))
        self.alternative_errors.append(int(alternative_wrong))

        self.primary.update(actual)
        self.alternative.update(actual)

        self.total_predictions += 1

        return {
            "active_predictor": self.active_name,
            "primary_prediction": primary_prediction,
            "alternative_prediction": alternative_prediction,
            "primary_wrong": primary_wrong,
            "alternative_wrong": alternative_wrong,
            "switch_count": self.switch_count,
        }
