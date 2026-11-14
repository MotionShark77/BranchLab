import pytest

from backend.three_bit_fsm import ThreeBitFSM

# Reset: 100, then X = 1,1,1,0,0,0,0 (from the hardware specification).
SPEC_SEQUENCE = [
    (1, (1, 1, 0)),
    (1, (1, 1, 1)),
    (1, (1, 1, 1)),
    (0, (1, 1, 0)),
    (0, (1, 0, 0)),
    (0, (0, 0, 0)),
    (0, (0, 0, 0)),
]


def test_initial_state_is_100():
    fsm = ThreeBitFSM()
    assert fsm.get_state() == (1, 0, 0)
    assert (fsm.t1, fsm.t2, fsm.t3) == (1, 0, 0)
    assert fsm.state_bits == "100"


def test_initial_prediction_is_not_taken():
    assert ThreeBitFSM().predict() == 0


@pytest.mark.parametrize(
    "state, expected",
    [((0, 0, 0), 0), ((1, 0, 0), 0), ((1, 1, 0), 1), ((1, 1, 1), 1)],
)
def test_prediction_is_t2(state, expected):
    fsm = ThreeBitFSM()
    fsm.t1, fsm.t2, fsm.t3 = state
    assert fsm.predict() == expected == state[1]


def test_spec_transition_sequence():
    fsm = ThreeBitFSM()
    for x, expected in SPEC_SEQUENCE:
        assert fsm.update(x) == expected
        assert fsm.get_state() == expected


@pytest.mark.parametrize(
    "state, x, expected",
    [
        ((0, 0, 0), 0, (0, 0, 0)),
        ((0, 0, 0), 1, (1, 0, 0)),
        ((1, 0, 0), 0, (0, 0, 0)),
        ((1, 0, 0), 1, (1, 1, 0)),
        ((1, 1, 0), 0, (1, 0, 0)),
        ((1, 1, 0), 1, (1, 1, 1)),
        ((1, 1, 1), 0, (1, 1, 0)),
        ((1, 1, 1), 1, (1, 1, 1)),
    ],
)
def test_every_transition(state, x, expected):
    fsm = ThreeBitFSM()
    fsm.t1, fsm.t2, fsm.t3 = state
    assert fsm.update(x) == expected


def test_repeated_taken_saturates_at_111():
    fsm = ThreeBitFSM()
    for _ in range(10):
        fsm.update(1)
        assert fsm.get_state() in [(1, 1, 0), (1, 1, 1)]
    assert fsm.get_state() == (1, 1, 1)
    assert fsm.predict() == 1


def test_repeated_not_taken_saturates_at_000():
    fsm = ThreeBitFSM()
    for _ in range(10):
        fsm.update(0)
    assert fsm.get_state() == (0, 0, 0)
    assert fsm.predict() == 0


def test_reset_restores_initial_state():
    fsm = ThreeBitFSM()
    fsm.update(1)
    fsm.update(1)
    fsm.reset()
    assert fsm.get_state() == (1, 0, 0)
    assert fsm.predict() == 0


def test_reset_after_not_taken():
    fsm = ThreeBitFSM()
    fsm.update(0)
    fsm.reset()
    assert fsm.get_state() == (1, 0, 0)


@pytest.mark.parametrize("bad", [2, -1, 1.0, 0.0, "1", None, True, False, [1]])
def test_invalid_outcome_rejected(bad):
    fsm = ThreeBitFSM()
    with pytest.raises(ValueError):
        fsm.update(bad)


def test_invalid_outcome_leaves_state_unchanged():
    fsm = ThreeBitFSM()
    fsm.update(1)
    before = fsm.get_state()
    with pytest.raises(ValueError):
        fsm.update(2)
    assert fsm.get_state() == before


def test_state_always_valid_for_all_input_sequences():
    # Exhaustive over every 10-bit outcome sequence.
    for pattern in range(1 << 10):
        fsm = ThreeBitFSM()
        for i in range(10):
            fsm.update((pattern >> i) & 1)
            assert fsm.get_state() in ThreeBitFSM.VALID_STATES


def test_only_four_states_reachable():
    seen = {(1, 0, 0)}
    frontier = [(1, 0, 0)]
    while frontier:
        state = frontier.pop()
        for x in (0, 1):
            fsm = ThreeBitFSM()
            fsm.t1, fsm.t2, fsm.t3 = state
            nxt = fsm.update(x)
            if nxt not in seen:
                seen.add(nxt)
                frontier.append(nxt)
    assert seen == set(ThreeBitFSM.VALID_STATES)
    assert len(seen) == 4


def test_state_name_and_bits():
    fsm = ThreeBitFSM()
    assert fsm.state_name == "Weakly Not Taken"
    fsm.update(1)
    assert fsm.state_bits == "110"
    assert fsm.state_name == "Weakly Taken"
