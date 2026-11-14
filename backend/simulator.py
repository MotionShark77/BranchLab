from backend.predictors import TwoBitPredictor


class BranchSimulator:
    def __init__(self, initial_state=0, misprediction_penalty=3):
        if not isinstance(misprediction_penalty, int) or isinstance(misprediction_penalty, bool) or misprediction_penalty < 0:
            raise ValueError("Misprediction penalty must be a non-negative integer.")

        self.predictor = TwoBitPredictor(initial_state)
        self.misprediction_penalty = misprediction_penalty
        self.history = []

    def process_branch(self, actual_outcome):
        state_before = self.predictor.state_bits
        prediction = self.predictor.prediction

        correct = prediction == actual_outcome

        state_after = self.predictor.update(actual_outcome)

        record = {
            "branch_number": len(self.history) + 1,
            "state_before": state_before,
            "prediction": prediction,
            "actual_outcome": actual_outcome,
            "correct": correct,
            "state_after": format(state_after, "02b"),
            "penalty_cycles": 0 if correct else self.misprediction_penalty,
        }

        self.history.append(record)

        return record

    def run(self, branch_trace):
        for outcome in branch_trace:
            self.process_branch(outcome)

        return self.get_results()

    def get_results(self):
        total = len(self.history)
        correct = sum(record["correct"] for record in self.history)
        mispredictions = total - correct

        return {
            "total_branches": total,
            "correct_predictions": correct,
            "mispredictions": mispredictions,
            "accuracy": (correct / total * 100) if total else 0.0,
            "misprediction_rate": (mispredictions / total * 100) if total else 0.0,
            "estimated_penalty_cycles": sum(
                record["penalty_cycles"] for record in self.history
            ),
            "final_state": self.predictor.state_bits,
            "history": self.history.copy(),
        }