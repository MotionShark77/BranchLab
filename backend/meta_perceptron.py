from backend._validation import check_int, check_outcome
from backend.adaptive import AdaptivePredictor
from backend.hysteresis import HysteresisPredictor
from backend.perceptron import PerceptronPredictor


class MetaPerceptronPredictor:
    """Second-level perceptron combining three base predictors.

    Base predictors (owned by this object, exactly these three):
        PerceptronPredictor, AdaptivePredictor, HysteresisPredictor.
    TwoBitPredictor and ThreeBitFSM are deliberately NOT inputs.

    Inputs: x = [1 (bias), p_perceptron, p_adaptive, p_hysteresis], each
    base prediction mapped Taken -> +1, Not Taken -> -1.

    Prediction: score = w . x ; Taken if score >= 0 (same convention as
    PerceptronPredictor).

    Training (PerceptronPredictor convention): with t = +1/-1 for the actual
    outcome, if sign(score) != t or |score| <= threshold:
        w_i += learning_rate * t * x_i   (bias input is 1)
    Weights are unbounded integers (no clipping).

    Initial weights: [0, 1, 1, 1] (bias 0, each base predictor 1), so the
    initial meta prediction is the majority vote of the three base predictors
    (no zero-score tie). With the initial base predictions (Perceptron Taken,
    Adaptive Not Taken, Hysteresis Not Taken) the first score is -1 and the
    first prediction is Not Taken.
    Default training threshold: 10 (the PerceptronPredictor default);
    learning_rate 1.

    Update order for every branch (prediction-before-update):
        1. read all three base predictions from their current states
        2. compute the meta prediction
        3. record them (``last_inputs`` / ``last_prediction``)
        4. train the meta weights with the actual outcome
        5. update the three base predictors
    update() recomputes step 1-2 from the unchanged states, so calling
    predict() first is optional but harmless (predict() has no side effects).
    """

    INITIAL_WEIGHTS = (0, 1, 1, 1)

    def __init__(self, threshold=10, learning_rate=1):
        check_int(threshold, "Threshold", 0)
        check_int(learning_rate, "Learning rate", 1)

        self.threshold = threshold
        self.learning_rate = learning_rate
        self.perceptron = PerceptronPredictor()
        self.adaptive = AdaptivePredictor()
        self.hysteresis = HysteresisPredictor()
        self.reset()

    def reset(self):
        self.perceptron.reset()
        self.adaptive.reset()
        self.hysteresis.reset()
        self.weights = list(self.INITIAL_WEIGHTS)
        self.last_inputs = None
        self.last_prediction = None

    def _base_predictions(self):
        return (
            self.perceptron.predict(),
            self.adaptive.predict(),
            self.hysteresis.predict(),
        )

    def _inputs(self, base):
        return [1] + [1 if p == 1 else -1 for p in base]

    def score(self):
        x = self._inputs(self._base_predictions())
        return sum(w * xi for w, xi in zip(self.weights, x))

    def predict(self):
        return 1 if self.score() >= 0 else 0

    @property
    def prediction(self):
        return self.predict()

    def update(self, actual):
        check_outcome(actual)

        # 1-3: predictions from current states, meta prediction, record.
        base = self._base_predictions()
        x = self._inputs(base)
        score = sum(w * xi for w, xi in zip(self.weights, x))
        prediction = 1 if score >= 0 else 0
        self.last_inputs = base
        self.last_prediction = prediction

        # 4: train the meta-perceptron.
        t = 1 if actual == 1 else -1
        predicted_sign = 1 if score >= 0 else -1
        if predicted_sign != t or abs(score) <= self.threshold:
            for i, xi in enumerate(x):
                self.weights[i] += self.learning_rate * t * xi

        # 5: only now update the base predictors.
        self.perceptron.update(actual)
        self.adaptive.update(actual)
        self.hysteresis.update(actual)

        return self.get_state()

    def get_state(self):
        return {
            "weights": tuple(self.weights),
            "score": self.score(),
            "perceptron": self.perceptron.get_state(),
            "adaptive": self.adaptive.get_state(),
            "hysteresis": self.hysteresis.get_state(),
        }
