from backend._validation import check_int, check_outcome


class HysteresisPredictor:
    """Custom consecutive-miss hysteresis predictor.

    This is NOT a conventional two-bit saturating counter and not a published
    industry design. The prediction only flips after ``threshold`` CONSECUTIVE
    contrary outcomes.

    Prediction mechanism
        Predict the stored direction (initially Not Taken).

    Internal state
        direction  current prediction, 0 or 1.
        contrary   count of consecutive outcomes that disagreed with
                   ``direction`` (0 .. threshold-1).

    Update rule
        outcome == direction -> contrary = 0
        outcome != direction -> contrary += 1; if contrary >= threshold:
                                direction = outcome, contrary = 0.

    Reset
        direction = initial_prediction (0), contrary = 0.

    Parameters
        threshold=2, initial_prediction=0.
    """

    def __init__(self, threshold=2, initial_prediction=0):
        check_int(threshold, "Threshold", 1)
        check_outcome(initial_prediction)

        self.threshold = threshold
        self.initial_prediction = initial_prediction
        self.reset()

    def reset(self):
        self.direction = self.initial_prediction
        self.contrary = 0

    def predict(self):
        return self.direction

    @property
    def prediction(self):
        return self.predict()

    def update(self, actual):
        check_outcome(actual)

        if actual == self.direction:
            self.contrary = 0
        else:
            self.contrary += 1
            if self.contrary >= self.threshold:
                self.direction = actual
                self.contrary = 0

        return self.get_state()

    def get_state(self):
        """Return (direction, contrary_count)."""
        return (self.direction, self.contrary)
