import pytest

from hardware.serial_client import BranchLabSerialClient


class FakeConnection:
    is_open = True

    def __init__(self, replies):
        self.replies = list(replies)
        self.sent = []

    def write(self, data):
        self.sent.append(data.decode("ascii"))

    def flush(self):
        pass

    def readline(self):
        return (self.replies.pop(0) + "\n").encode("ascii") if self.replies else b""

    def reset_input_buffer(self):
        pass

    def close(self):
        self.is_open = False


def client_with(*replies):
    connection = FakeConnection(replies)
    return BranchLabSerialClient(connection=connection), connection


def test_ping():
    client, _ = client_with("PONG,BranchLab,1")

    assert client.ping() == "PONG,BranchLab,1"


def test_reset_sends_mode():
    client, connection = client_with("OK,RESET,PERCEPTRON")

    client.reset("perceptron")

    assert connection.sent == ["RESET,PERCEPTRON\n"]


def test_reset_rejects_unknown_predictor():
    client, _ = client_with()

    with pytest.raises(ValueError):
        client.reset("adaptive")


def test_predict_parses_prediction_and_state():
    client, _ = client_with("PREDICTION,1,STATE,-7")

    assert client.predict() == {"prediction": 1, "state": -7}


def test_update_parses_response():
    client, connection = client_with("UPDATED,STATE,2,TOTAL,5,ERRORS,1")

    assert client.update(1) == {"state": 2, "total_predictions": 5, "total_errors": 1}
    assert connection.sent == ["UPDATE,1\n"]


def test_update_rejects_invalid_outcome_without_sending():
    client, connection = client_with()

    with pytest.raises(ValueError):
        client.update(2)

    assert connection.sent == []


def test_arduino_error_raises():
    client, _ = client_with("ERROR,UPDATE_REQUIRED")

    with pytest.raises(RuntimeError):
        client.predict()


def test_silence_raises_timeout():
    client, _ = client_with()

    with pytest.raises(TimeoutError):
        client.ping()


def test_malformed_prediction_raises():
    client, _ = client_with("PREDICTION,1")

    with pytest.raises(RuntimeError):
        client.predict()


def test_reset_sends_three_bit_fsm_mode():
    client, connection = client_with("OK,RESET,THREE_BIT_FSM")

    assert client.reset("three_bit_fsm") == "OK,RESET,THREE_BIT_FSM"
    assert connection.sent == ["RESET,THREE_BIT_FSM\n"]


def test_update_parses_fsm_extra_fields():
    client, _ = client_with("UPDATED,STATE,6,TOTAL,1,ERRORS,1,ACTUAL,1,BEFORE,4")

    assert client.update(1) == {
        "state": 6,
        "total_predictions": 1,
        "total_errors": 1,
        "actual": 1,
        "state_before": 4,
    }


@pytest.mark.parametrize("reply", [
    "UPDATED,STATE,6,TOTAL,1,ERRORS,1,ACTUAL",
    "UPDATED,STATE,6,TOTAL,1,ERRORS,1,BOGUS,1",
])
def test_update_rejects_malformed_extra_fields(reply):
    client, _ = client_with(reply)

    with pytest.raises(RuntimeError):
        client.update(1)


@pytest.mark.parametrize("error", ["ERROR,HW_FAULT", "ERROR,HW_STATE_INVALID,010",
                                   "ERROR,HW_READ_UNSTABLE", "ERROR,RESET_FAILED,111"])
def test_hardware_errors_raise(error):
    client, _ = client_with(error)

    with pytest.raises(RuntimeError):
        client.predict()


# ---------------------------------------------------------------------------
# Phase 6A: leds() method
# ---------------------------------------------------------------------------

def test_leds_sends_correct_command():
    client, connection = client_with("LEDS_OK,FSM_PRED,0,FSM_STATE,4")

    result = client.leds(0, 0, 0, 0)

    assert connection.sent == ["LEDS,0,0,0,0\n"]
    assert result == {"fsm_pred": 0, "fsm_state": 4}


def test_leds_parses_fsm_taken():
    client, _ = client_with("LEDS_OK,FSM_PRED,1,FSM_STATE,6")

    result = client.leds(1, 0, 1, 0)

    assert result == {"fsm_pred": 1, "fsm_state": 6}


def test_leds_rejects_invalid_prediction_without_sending():
    client, connection = client_with()

    with pytest.raises(ValueError):
        client.leds(2, 0, 0, 0)

    assert connection.sent == []


def test_leds_rejects_negative_prediction():
    client, connection = client_with()

    with pytest.raises(ValueError):
        client.leds(0, -1, 0, 0)

    assert connection.sent == []


def test_leds_raises_on_malformed_response():
    client, _ = client_with("LEDS_OK,FSM_PRED,0")  # missing FSM_STATE field

    with pytest.raises(RuntimeError):
        client.leds(0, 0, 0, 0)


def test_leds_raises_on_hardware_error():
    client, _ = client_with("ERROR,HW_FAULT")

    with pytest.raises(RuntimeError):
        client.leds(0, 0, 0, 0)


def test_leds_raises_on_invalid_values_error():
    client, _ = client_with("ERROR,INVALID_LED_VALUES")

    with pytest.raises(RuntimeError) as exc_info:
        client.leds(0, 0, 0, 0)
    assert "ERROR,INVALID_LED_VALUES" in str(exc_info.value)


def test_leds_all_combinations_send_correct_string():
    for p, a, h, m in [(0, 0, 0, 0), (1, 0, 0, 0), (0, 1, 0, 0), (1, 1, 1, 1), (1, 0, 1, 0)]:
        client, connection = client_with("LEDS_OK,FSM_PRED,0,FSM_STATE,4")
        client.leds(p, a, h, m)
        assert connection.sent == [f"LEDS,{p},{a},{h},{m}\n"]

