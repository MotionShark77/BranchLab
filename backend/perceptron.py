class PerceptronPredictor:
    def __init__(self, history_length=8, threshold=10, learning_rate=1):
        if not isinstance(history_length, int) or isinstance(history_length, bool) or history_length < 1:
            raise ValueError("History length must be a positive integer.")

        if not isinstance(threshold, int) or isinstance(threshold, bool) or threshold < 0:
            raise ValueError("Threshold must be a non-negative integer.")

        if not isinstance(learning_rate, int) or isinstance(learning_rate, bool) or learning_rate < 1:
            raise ValueError("Learning rate must be a positive integer.")

        self.history_length = history_length
        self.threshold = threshold
        self.learning_rate = learning_rate

        self.reset()

    def reset(self):
        """Return to the initial weights (all 0) and history (all not taken)."""
        self.weights = [0] * (self.history_length + 1)
        self.history = [-1] * self.history_length

    def predict(self):
        return self.prediction

    def get_state(self):
        """Return (weights tuple, history tuple)."""
        return (tuple(self.weights), tuple(self.history))

    def score(self):
        total = self.weights[0]

        for weight, outcome in zip(self.weights[1:], self.history):
            total += weight * outcome

        return total

    @property
    def prediction(self):
        return 1 if self.score() >= 0 else 0

    def update(self, actual_outcome):
        if actual_outcome not in (0, 1) or isinstance(actual_outcome, bool):
            raise ValueError("Actual outcome must be 0 or 1.")

        actual_sign = 1 if actual_outcome == 1 else -1
        current_score = self.score()
        predicted_sign = 1 if current_score >= 0 else -1

        if (
            predicted_sign != actual_sign
            or abs(current_score) <= self.threshold
        ):
            self.weights[0] += self.learning_rate * actual_sign

            for index, outcome in enumerate(self.history):
                self.weights[index + 1] += (
                    self.learning_rate * actual_sign * outcome
                )

        self.history = self.history[1:] + [actual_sign]

        return self.prediction