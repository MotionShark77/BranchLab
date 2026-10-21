class TwoBitPredictor:
    def __init__(self, initial_state=0):
        if initial_state not in range(4):
            raise ValueError("Initial state must be between 0 and 3")

        self.state = initial_state

    def predict(self):
        return (self.state >> 1) & 1

    def update(self, actual):
        if actual not in (0, 1):
            raise ValueError("Actual outcome must be 0 or 1")

        if actual == 1:
            self.state = min(self.state + 1, 3)
        else:
            self.state = max(self.state - 1, 0)
