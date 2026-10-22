from collections import deque


class PerceptronPredictor:
    def __init__(self, history_length=8, theta=None):
        if history_length < 1:
            raise ValueError("History length must be positive")

        self.history_length = history_length

        if theta is None:
            theta = int(1.93 * history_length + 14)

        if theta < 1:
            raise ValueError("Threshold must be positive")

        self.theta = theta

        # Weight 0 is the bias; remaining weights represent history.
        self.weights = [0] * (history_length + 1)

        # -1 = Not Taken, +1 = Taken.
        self.history = deque(
            [-1] * history_length,
            maxlen=history_length
        )

    def score(self):
        total = self.weights[0]

        for weight, outcome in zip(
            self.weights[1:],
            self.history
        ):
            total += weight * outcome

        return total

    def predict(self):
        return 1 if self.score() >= 0 else 0

    def update(self, actual):
        if actual not in (0, 1):
            raise ValueError("Actual outcome must be 0 or 1")

        target = 1 if actual == 1 else -1
        score = self.score()

        # Train on mistakes and low-confidence predictions.
        if (target * score <= self.theta):
            self.weights[0] += target

            for i, outcome in enumerate(self.history):
                self.weights[i + 1] += target * outcome

        # Record the latest outcome for future predictions.
        self.history.append(target)
