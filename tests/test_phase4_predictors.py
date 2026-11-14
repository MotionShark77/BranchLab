"""Phase 4: Adaptive, Hysteresis and Meta-Perceptron predictors (software only)."""
import itertools

import pytest

from backend.adaptive import AdaptivePredictor
from backend.benchmark import evaluate_predictor
from backend.hysteresis import HysteresisPredictor
from backend.meta_perceptron import MetaPerceptronPredictor
from backend.perceptron import PerceptronPredictor
from backend.predictors import TwoBitPredictor
from backend.three_bit_fsm import ThreeBitFSM
from backend.workloads import (
    alternating_workload,
    loop_workload,
    mostly_not_taken_workload,
    nested_loop_workload,
)
from hardware.hardware_experiment import run_experiment
from hardware.software_model import (
    PREDICTOR_NAMES,
    SoftwareModelClient,
    make_predictor,
    observable_state,
)

BAD_INPUTS = [2, -1, True, False, 1.0, "1", None]
NEW = [AdaptivePredictor, HysteresisPredictor, MetaPerceptronPredictor]
WORKLOADS = [
    loop_workload(), alternating_workload(), mostly_not_taken_workload(),
    nested_loop_workload(), [1] * 30, [0] * 30,
]


# ---------------- common interface ----------------
@pytest.mark.parametrize("cls", NEW)
def test_interface_and_initial_prediction(cls):
    p = cls()
    assert p.predict() in (0, 1)
    assert p.prediction == p.predict()
    p.get_state()
    p.reset()


@pytest.mark.parametrize("cls", NEW)
@pytest.mark.parametrize("bad", BAD_INPUTS)
def test_invalid_update_rejected_and_state_unchanged(cls, bad):
    p = cls()
    p.update(1)
    before = p.get_state()
    with pytest.raises(ValueError):
        p.update(bad)
    assert p.get_state() == before


@pytest.mark.parametrize("cls", NEW)
@pytest.mark.parametrize("trace", WORKLOADS)
def test_deterministic_and_reset_restores_initial(cls, trace):
    a, b = cls(), cls()
    initial = a.get_state()
    out_a = [(a.predict(), a.update(x))[0] for x in trace]
    out_b = [(b.predict(), b.update(x))[0] for x in trace]
    assert out_a == out_b
    a.reset()
    assert a.get_state() == initial
    assert [(a.predict(), a.update(x))[0] for x in trace] == out_a


# ---------------- Adaptive ----------------
def test_adaptive_initial_state():
    p = AdaptivePredictor()
    assert p.history == 0 and p.history_bits_string == "0000"
    assert p.pht == [1] * 16
    assert p.predict() == 0


def test_adaptive_update_order_counter_then_history():
    p = AdaptivePredictor()
    p.update(1)  # counter at history 0000 -> 2, then history -> 0001
    assert p.pht[0] == 2
    assert p.history_bits_string == "0001"
    assert p.pht[1] == 1


def test_adaptive_history_is_4_bits():
    p = AdaptivePredictor()
    for x in [1, 1, 1, 1, 1, 0]:
        p.update(x)
    assert p.history_bits_string == "1110"
    assert p.history < 16


def test_adaptive_repeated_taken_and_saturation():
    p = AdaptivePredictor()
    for _ in range(20):
        p.update(1)
    assert p.history_bits_string == "1111"
    assert p.predict() == 1  # entry 1111 trained by earlier taken outcomes
    assert all(0 <= c <= 3 for c in p.pht)


def test_adaptive_repeated_not_taken():
    p = AdaptivePredictor()
    for _ in range(20):
        assert p.predict() == 0
        p.update(0)
    assert p.pht[0] == 0  # saturated at 0
    assert p.history == 0


def test_adaptive_learns_alternation():
    p = AdaptivePredictor()
    trace = alternating_workload(200)
    hits = []
    for x in trace:
        hits.append(p.predict() == x)
        p.update(x)
    assert all(hits[-100:])


def test_adaptive_pattern_two_bit_cannot_learn():
    trace = [1, 1, 0] * 60
    a = evaluate_predictor(AdaptivePredictor(), trace)["accuracy"]
    t = evaluate_predictor(TwoBitPredictor(initial_state=1), trace)["accuracy"]
    assert a > t


@pytest.mark.parametrize("kwargs", [
    {"history_bits": 0}, {"history_bits": True}, {"history_bits": 2.0},
    {"initial_counter": 4}, {"initial_counter": -1}, {"initial_counter": True},
])
def test_adaptive_invalid_config(kwargs):
    with pytest.raises(ValueError):
        AdaptivePredictor(**kwargs)


# ---------------- Hysteresis ----------------
def test_hysteresis_initial():
    p = HysteresisPredictor()
    assert p.predict() == 0 and p.get_state() == (0, 0) and p.threshold == 2


def test_hysteresis_single_contrary_does_not_flip():
    p = HysteresisPredictor()
    p.update(1)
    assert p.predict() == 0 and p.get_state() == (0, 1)


def test_hysteresis_two_consecutive_contrary_flip_and_reset_counter():
    p = HysteresisPredictor()
    p.update(1)
    p.update(1)
    assert p.predict() == 1 and p.get_state() == (1, 0)


def test_hysteresis_matching_outcome_resets_counter():
    p = HysteresisPredictor()
    p.update(1)
    p.update(0)
    assert p.get_state() == (0, 0)
    p.update(1)
    assert p.predict() == 0  # still needs two in a row


def test_hysteresis_flips_back_after_two_not_taken():
    p = HysteresisPredictor()
    for x in (1, 1, 0):
        p.update(x)
    assert p.predict() == 1
    p.update(0)
    assert p.predict() == 0


def test_hysteresis_repeated_outcomes():
    p = HysteresisPredictor()
    for _ in range(10):
        p.update(0)
    assert p.get_state() == (0, 0)
    for _ in range(10):
        p.update(1)
    assert p.get_state() == (1, 0)


def test_hysteresis_alternating_never_flips():
    p = HysteresisPredictor()
    for x in alternating_workload(50):
        assert p.predict() == 0
        p.update(x)


def test_hysteresis_differs_from_two_bit_counter():
    # After 1,1,1 a 2-bit counter from 0 is at 3 and needs two NT to flip;
    # hysteresis needs two contrary too -- but from NT with a single T then NT,
    # the counter keeps memory while hysteresis forgets.
    h, t = HysteresisPredictor(), TwoBitPredictor(initial_state=1)
    for x in (1, 0, 1):
        h.update(x)
        t.update(x)
    assert h.predict() == 0 and t.prediction == 1


def test_hysteresis_custom_threshold_and_invalid_config():
    p = HysteresisPredictor(threshold=3)
    p.update(1)
    p.update(1)
    assert p.predict() == 0
    p.update(1)
    assert p.predict() == 1
    for kwargs in ({"threshold": 0}, {"threshold": True}, {"initial_prediction": 2}):
        with pytest.raises(ValueError):
            HysteresisPredictor(**kwargs)


# ---------------- Meta-Perceptron ----------------
def test_meta_initial_state():
    m = MetaPerceptronPredictor()
    assert m.weights == [0, 1, 1, 1]
    assert m.threshold == 10 and m.learning_rate == 1
    # inputs: perceptron T(+1), adaptive N(-1), hysteresis N(-1) -> score -1
    assert m.score() == -1 and m.predict() == 0
    assert m.last_inputs is None


def test_meta_uses_exactly_three_base_predictors():
    m = MetaPerceptronPredictor()
    assert isinstance(m.perceptron, PerceptronPredictor)
    assert isinstance(m.adaptive, AdaptivePredictor)
    assert isinstance(m.hysteresis, HysteresisPredictor)
    assert not any(isinstance(v, (TwoBitPredictor, ThreeBitFSM)) for v in vars(m).values())
    assert len(m.weights) == 4  # bias + 3


def test_meta_first_update_training_and_order():
    m = MetaPerceptronPredictor()
    m.update(0)
    # base predictions before update: perceptron T(+1), adaptive N(-1), hysteresis N(-1)
    assert m.last_inputs == (1, 0, 0)
    assert m.last_prediction == 0
    # score -1: correct but |score| <= threshold -> train with t=-1, x=[1,1,-1,-1]
    assert m.weights == [-1, 0, 2, 2]


def test_meta_prediction_before_update_ordering():
    calls = []

    class Spy:
        def __init__(self, name, inner):
            self.name, self.inner = name, inner

        def predict(self):
            calls.append(("predict", self.name))
            return self.inner.predict()

        def update(self, x):
            calls.append(("update", self.name))
            return self.inner.update(x)

        def get_state(self):
            return self.inner.get_state()

    m = MetaPerceptronPredictor()
    m.perceptron = Spy("p", m.perceptron)
    m.adaptive = Spy("a", m.adaptive)
    m.hysteresis = Spy("h", m.hysteresis)
    m.update(1)
    kinds = [k for k, _ in calls]
    # the first six calls: all three predictions, then all three updates.
    # (the trailing get_state() re-reads predictions AFTER the updates.)
    assert kinds[:6] == ["predict"] * 3 + ["update"] * 3
    assert m.last_inputs == (1, 0, 0)


def test_meta_matches_independent_reference_over_traces():
    for trace in WORKLOADS:
        m = MetaPerceptronPredictor()
        p, a, h = PerceptronPredictor(), AdaptivePredictor(), HysteresisPredictor()
        w = [0, 1, 1, 1]
        for actual in trace:
            x = [1] + [1 if b.predict() else -1 for b in (p, a, h)]
            s = sum(wi * xi for wi, xi in zip(w, x))
            assert m.predict() == (1 if s >= 0 else 0)
            t = 1 if actual else -1
            if (1 if s >= 0 else -1) != t or abs(s) <= 10:
                w = [wi + t * xi for wi, xi in zip(w, x)]
            m.update(actual)
            for b in (p, a, h):
                b.update(actual)
            assert m.weights == w


def test_meta_repeated_taken_and_not_taken():
    m = MetaPerceptronPredictor()
    for _ in range(40):
        m.update(1)
    assert m.predict() == 1
    m.reset()
    for _ in range(40):
        m.update(0)
    assert m.predict() == 0


def test_meta_alternating_runs_and_is_reasonable():
    acc = evaluate_predictor(MetaPerceptronPredictor(), alternating_workload(200))["accuracy"]
    assert acc > 50.0


def test_meta_reset_resets_bases_and_weights():
    m = MetaPerceptronPredictor()
    for x in alternating_workload(30):
        m.update(x)
    m.reset()
    assert m.weights == [0, 1, 1, 1]
    assert m.adaptive.get_state() == AdaptivePredictor().get_state()
    assert m.hysteresis.get_state() == (0, 0)
    assert m.perceptron.get_state() == PerceptronPredictor().get_state()
    assert m.last_inputs is None


def test_meta_invalid_config():
    for kwargs in ({"threshold": -1}, {"learning_rate": 0}, {"threshold": True}):
        with pytest.raises(ValueError):
            MetaPerceptronPredictor(**kwargs)


# ---------------- TwoBit(1) == ThreeBitFSM ----------------
def test_two_bit_initial_1_equals_three_bit_fsm_exhaustive():
    for n in range(0, 13):
        for seq in itertools.product((0, 1), repeat=n):
            tb, fsm = TwoBitPredictor(initial_state=1), ThreeBitFSM()
            assert tb.prediction == fsm.predict()
            for x in seq:
                tb.update(x)
                fsm.update(x)
                assert tb.prediction == fsm.predict()
                assert fsm.get_state() == {
                    0: (0, 0, 0), 1: (1, 0, 0), 2: (1, 1, 0), 3: (1, 1, 1)
                }[tb.state]


@pytest.mark.parametrize("trace", WORKLOADS)
def test_two_bit_equals_fsm_on_workloads(trace):
    tb, fsm = TwoBitPredictor(initial_state=1), ThreeBitFSM()
    for x in trace:
        assert tb.prediction == fsm.prediction
        tb.update(x)
        fsm.update(x)


# ---------------- registration & experiment runner ----------------
def test_registry_contains_five_final_predictors_plus_legacy():
    assert set(PREDICTOR_NAMES) == {
        "perceptron", "adaptive", "hysteresis", "meta_perceptron",
        "three_bit_fsm", "two_bit",
    }


@pytest.mark.parametrize("name,cls", [
    ("adaptive", AdaptivePredictor),
    ("hysteresis", HysteresisPredictor),
    ("meta_perceptron", MetaPerceptronPredictor),
    ("ADAPTIVE", AdaptivePredictor),
])
def test_make_predictor(name, cls):
    assert isinstance(make_predictor(name), cls)


def test_three_bit_fsm_still_separate_class():
    assert type(make_predictor("three_bit_fsm")) is ThreeBitFSM


def test_observable_state_values():
    a = make_predictor("adaptive")
    assert observable_state(a) == 1
    h = make_predictor("hysteresis")
    h.update(1)
    assert observable_state(h) == 1  # direction 0, contrary 1
    h.update(1)
    assert observable_state(h) == 2  # direction 1, contrary 0
    assert observable_state(make_predictor("meta_perceptron")) == -1


@pytest.mark.parametrize("name", ["adaptive", "hysteresis", "meta_perceptron"])
@pytest.mark.parametrize("trace", WORKLOADS)
def test_experiment_runner_integration(name, trace):
    result = run_experiment(SoftwareModelClient(), trace, name)
    assert result["predictor"] == name
    assert result["total_predictions"] == len(trace)
    assert result["mismatches_vs_software"] == 0
    assert result["errors"] == result["software_errors"]
    # independent accuracy check using prediction-before-update
    ref = make_predictor(name)
    errs = 0
    for x in trace:
        errs += int(ref.prediction != x)
        ref.update(x)
    assert result["errors"] == errs
    # reproducible
    again = run_experiment(SoftwareModelClient(), trace, name)
    assert again["records"] == result["records"]


@pytest.mark.parametrize("name", ["adaptive", "hysteresis", "meta_perceptron"])
def test_runner_resets_between_experiments(name):
    client = SoftwareModelClient()
    first = run_experiment(client, alternating_workload(25), name)
    second = run_experiment(client, alternating_workload(25), name)
    assert first["records"] == second["records"]


def test_hardware_client_rejects_software_only_predictors():
    from hardware.serial_client import PREDICTORS

    for name in ("adaptive", "hysteresis", "meta_perceptron"):
        assert name not in PREDICTORS
