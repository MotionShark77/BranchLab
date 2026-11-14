class ThreeBitFSM:
    """
    Software model of the three-bit hardware FSM branch predictor.

    State bits (hardware pins): t1 = D5, t2 = D6, t3 = D7.
    Prediction = t2.

    Next-state equations (X = actual outcome, D2):
        t1_next = X OR t2
        t2_next = (X AND t1) OR t3
        t3_next = X AND t2

    Reachable states (t1 t2 t3):
        000: Strongly Not Taken
        100: Weakly Not Taken   (reset state)
        110: Weakly Taken
        111: Strongly Taken

    This is a four-state predictor stored in three bits,
    not an eight-state binary counter.
    """

    INITIAL_STATE = (1, 0, 0)

    VALID_STATES = {
        (0, 0, 0): "Strongly Not Taken",
        (1, 0, 0): "Weakly Not Taken",
        (1, 1, 0): "Weakly Taken",
        (1, 1, 1): "Strongly Taken",
    }

    def __init__(self):
        self.t1, self.t2, self.t3 = self.INITIAL_STATE

    def reset(self):
        """Return to the initial state 100."""
        self.t1, self.t2, self.t3 = self.INITIAL_STATE

    def predict(self):
        """Return 1 for Taken, 0 for Not Taken (the value of t2)."""
        return self.t2

    @property
    def prediction(self):
        """Same as predict(); matches the other predictors' interface."""
        return self.predict()

    def update(self, actual):
        """Apply the next-state equations and return the new state (t1, t2, t3)."""
        if not isinstance(actual, int) or isinstance(actual, bool) or actual not in (0, 1):
            raise ValueError("Actual outcome must be 0 or 1.")

        x = int(actual)
        t1, t2, t3 = self.t1, self.t2, self.t3

        self.t1 = x | t2
        self.t2 = (x & t1) | t3
        self.t3 = x & t2

        return self.get_state()

    def get_state(self):
        """Return the current state as a tuple (t1, t2, t3)."""
        return (self.t1, self.t2, self.t3)

    @property
    def state_bits(self):
        """Return the current state as a string such as '100'."""
        return f"{self.t1}{self.t2}{self.t3}"

    @property
    def state_name(self):
        return self.VALID_STATES[self.get_state()]
