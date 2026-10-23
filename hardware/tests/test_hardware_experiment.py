import unittest

from hardware.hardware_experiment import generate_trace, run_experiment


class MockArduinoClient:
    def __init__(self, initial_state=0):
        self.state = initial_state
        self.pending = None
        self.total_predictions = 0
        self.total_errors = 0
        self.events = []

    def reset(self, predictor="two_bit"):
        self.state = 0
        self.pending = None
        self.total_predictions = 0
        self.total_errors = 0
        self.events.append("reset")

    def reset_two_bit(self):
        return self.reset("two_bit")

    def predict(self):
        if self.pending is not None:
            raise RuntimeError("Prediction already pending")

        prediction = (self.state >> 1) & 1
        self.pending = prediction
        self.events.append("predict")
        return {"prediction": prediction, "state": self.state}

    def update(self, actual):
        if self.pending is None:
            raise RuntimeError("Prediction required before update")

        self.events.append(("update", actual))

        if self.pending != actual:
            self.total_errors += 1

        if actual == 1:
            self.state = min(self.state + 1, 3)
        else:
            self.state = max(self.state - 1, 0)

        self.total_predictions += 1
        self.pending = None

        return {
            "state": self.state,
            "total_predictions": self.total_predictions,
            "total_errors": self.total_errors,
        }


class HardwareExperimentTests(unittest.TestCase):
    def test_outcome_is_sent_after_prediction(self):
        client = MockArduinoClient()

        run_experiment(client, [1, 0, 1])

        self.assertEqual(
            client.events,
            [
                "reset",
                "predict", ("update", 1),
                "predict", ("update", 0),
                "predict", ("update", 1),
            ],
        )

    def test_results_have_expected_counts(self):
        client = MockArduinoClient()

        result = run_experiment(client, [1, 1, 1, 1])

        self.assertEqual(result["total_predictions"], 4)
        self.assertEqual(result["errors"], 2)
        self.assertEqual(result["accuracy_percent"], 50.0)

    def test_empty_trace(self):
        result = run_experiment(MockArduinoClient(), [])

        self.assertEqual(result["total_predictions"], 0)
        self.assertEqual(result["errors"], 0)
        self.assertEqual(result["accuracy_percent"], 0.0)

    def test_workload_lengths(self):
        for workload in (
            "taken",
            "not_taken",
            "alternating",
            "loop",
            "random",
            "changing_bias",
        ):
            with self.subTest(workload=workload):
                trace = generate_trace(workload, 50, 42)
                self.assertEqual(len(trace), 50)
                self.assertTrue(all(value in (0, 1) for value in trace))

    def test_random_trace_is_reproducible(self):
        first = generate_trace("random", 100, 42)
        second = generate_trace("random", 100, 42)

        self.assertEqual(first, second)


if __name__ == "__main__":
    unittest.main()
