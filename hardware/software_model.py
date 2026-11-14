"""Software reference model used to check the Arduino predictors.

It wraps the backend predictors behind the same interface as
BranchLabSerialClient, so an experiment can run without hardware
(``--simulate``) and so the hardware output can be compared with the
software output branch by branch.
"""

from backend.adaptive import AdaptivePredictor
from backend.hysteresis import HysteresisPredictor
from backend.meta_perceptron import MetaPerceptronPredictor
from backend.perceptron import PerceptronPredictor
from backend.predictors import TwoBitPredictor
from backend.three_bit_fsm import ThreeBitFSM

# two_bit is a legacy/comparison model. The five final BranchLab predictors are
# perceptron, adaptive, hysteresis, meta_perceptron and three_bit_fsm. Only
# two_bit, perceptron and three_bit_fsm exist in the Arduino firmware.
PREDICTOR_NAMES = (
    "two_bit",
    "perceptron",
    "adaptive",
    "hysteresis",
    "meta_perceptron",
    "three_bit_fsm",
)


def make_predictor(name):
    key = name.lower()

    if key == "two_bit":
        return TwoBitPredictor()

    if key == "perceptron":
        return PerceptronPredictor()

    if key == "adaptive":
        return AdaptivePredictor()

    if key == "hysteresis":
        return HysteresisPredictor()

    if key == "meta_perceptron":
        return MetaPerceptronPredictor()

    if key == "three_bit_fsm":
        return ThreeBitFSM()

    raise ValueError(
        f"Unknown predictor {name!r}. Choose from: {', '.join(PREDICTOR_NAMES)}"
    )


def observable_state(predictor):
    """The value the firmware reports as STATE.

    Two-bit counter: the counter state (0-3).
    Perceptron: the signed score used for the prediction.
    Three-bit FSM: the bits t1 t2 t3 read as a binary number
    (100 -> 4, 110 -> 6, 111 -> 7, 000 -> 0). This is only a label for the
    four valid states, not a counter value.
    Adaptive (software only): the 2-bit PHT counter selected by the history.
    Hysteresis (software only): 2 * direction + contrary_count (0-3 for N=2).
    Meta-Perceptron (software only): the meta score.
    """
    if isinstance(predictor, TwoBitPredictor):
        return predictor.state

    if isinstance(predictor, ThreeBitFSM):
        return int(predictor.state_bits, 2)

    if isinstance(predictor, AdaptivePredictor):
        return predictor.counter

    if isinstance(predictor, HysteresisPredictor):
        return 2 * predictor.direction + predictor.contrary

    return predictor.score()


class SoftwareModelClient:
    def __init__(self):
        self._predictor = None
        self.total_predictions = 0
        self.total_errors = 0
        self._pending = None

    @property
    def model(self):
        """The underlying reference predictor (for debugging), or None."""
        return self._predictor

    def ping(self):
        return "PONG,BranchLab,1"

    def reset(self, predictor="two_bit"):
        self._predictor = make_predictor(predictor)
        self.total_predictions = 0
        self.total_errors = 0
        self._pending = None
        return f"OK,RESET,{predictor.upper()}"

    def predict(self):
        prediction = self._predictor.prediction
        self._pending = prediction

        return {
            "prediction": prediction,
            "state": observable_state(self._predictor),
        }

    def leds(self, perceptron, adaptive, hysteresis, meta):
        """Software equivalent of the firmware LEDS command.

        Reads the FSM prediction from the reference model and records the
        prediction handshake so that update() works correctly afterwards.
        Returns {"fsm_pred": 0|1, "fsm_state": int}.
        """
        for name, val in (
            ("perceptron", perceptron),
            ("adaptive", adaptive),
            ("hysteresis", hysteresis),
            ("meta", meta),
        ):
            if val not in (0, 1):
                raise ValueError(f"{name} prediction must be 0 or 1")

        fsm_pred = self._predictor.prediction
        fsm_state = observable_state(self._predictor)
        self._pending = fsm_pred
        return {"fsm_pred": fsm_pred, "fsm_state": fsm_state}

    def update(self, actual):
        if actual not in (0, 1):
            raise ValueError("Actual outcome must be 0 or 1")

        if self._pending != actual:
            self.total_errors += 1

        self._predictor.update(actual)
        self.total_predictions += 1

        return {
            "state": observable_state(self._predictor),
            "total_predictions": self.total_predictions,
            "total_errors": self.total_errors,
        }

    def close(self):
        pass

    def __enter__(self):
        return self

    def __exit__(self, exc_type, exc_value, traceback):
        self.close()
