class TwoBitPredictor:
    """
    Two-bit saturating-counter branch predictor.

    States:
        00: Strongly Not Taken
        01: Weakly Not Taken
        10: Weakly Taken
        11: Strongly Taken
    """

    def __init__(self, initial_state=0):
        if not isinstance(initial_state, int) or isinstance(initial_state, bool) or initial_state not in range(4):
            raise ValueError("Initial state must be an integer between 0 and 3.")

        self.state = initial_state

    @property
    def prediction(self):
        """Return 1 for Taken and 0 for Not Taken."""
        return (self.state >> 1) & 1

    def update(self, actual_outcome):
        """Update the predictor and return the new state."""

        if actual_outcome not in (0, 1) or isinstance(actual_outcome, bool):
            raise ValueError("Actual outcome must be 0 or 1.")

        if actual_outcome == 1:
            self.state = min(self.state + 1, 3)
        else:
            self.state = max(self.state - 1, 0)

        return self.state

    @property
    def state_bits(self):
        """Return the current state as a two-bit binary string."""
        return format(self.state, "02b")