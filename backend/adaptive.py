from backend._validation import check_int, check_outcome


class AdaptivePredictor:
    """Global-history two-level adaptive branch predictor.

    Inspired by the two-level adaptive approach of Yeh and Patt. It is NOT a
    complete reproduction of any specific published configuration.

    Prediction mechanism
        A global history register (GHR) of the last ``history_bits`` outcomes
        indexes a Pattern History Table (PHT) of 2-bit saturating counters.
        Prediction = MSB of the selected counter (counter >= 2 -> Taken).

    Internal state
        history   GHR as an integer; newest outcome in bit 0. Default 4 bits.
        pht       2**history_bits counters, each 0..3.

    Update rule (in this order)
        1. Saturating-increment (Taken) / decrement (Not Taken) the counter
           selected by the CURRENT history.
        2. Shift the outcome into the GHR (oldest bit dropped).

    Reset
        history = 0000, every counter = ``initial_counter`` (default 1,
        weakly not taken).

    Parameters
        history_bits=4, initial_counter=1 (0..3).
    """

    def __init__(self, history_bits=4, initial_counter=1):
        check_int(history_bits, "History bits", 1)
        if (
            isinstance(initial_counter, bool)
            or not isinstance(initial_counter, int)
            or initial_counter not in range(4)
        ):
            raise ValueError("Initial counter must be an integer between 0 and 3.")

        self.history_bits = history_bits
        self.initial_counter = initial_counter
        self.reset()

    def reset(self):
        self.history = 0
        self.pht = [self.initial_counter] * (1 << self.history_bits)

    @property
    def counter(self):
        """Counter selected by the current history."""
        return self.pht[self.history]

    def predict(self):
        return (self.counter >> 1) & 1

    @property
    def prediction(self):
        return self.predict()

    def update(self, actual):
        check_outcome(actual)

        if actual == 1:
            self.pht[self.history] = min(self.pht[self.history] + 1, 3)
        else:
            self.pht[self.history] = max(self.pht[self.history] - 1, 0)

        mask = (1 << self.history_bits) - 1
        self.history = ((self.history << 1) | actual) & mask

        return self.get_state()

    def get_state(self):
        """Return (history_bits_string, tuple_of_pht_counters)."""
        return (format(self.history, f"0{self.history_bits}b"), tuple(self.pht))

    @property
    def history_bits_string(self):
        return format(self.history, f"0{self.history_bits}b")
