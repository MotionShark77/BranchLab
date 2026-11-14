"""USB-serial client for the BranchLab Arduino firmware."""

import time

PREDICTORS = {
    "two_bit": "TWO_BIT",
    "perceptron": "PERCEPTRON",
    # Physical IC circuit. The firmware reads t1..t3 from the circuit; this
    # mode has not been verified on real hardware yet.
    "three_bit_fsm": "THREE_BIT_FSM",
}


class BranchLabSerialClient:
    def __init__(self, port=None, baudrate=9600, timeout=2, connection=None):
        if connection is None:
            import serial

            connection = serial.Serial(
                port=port,
                baudrate=baudrate,
                timeout=timeout,
            )
            time.sleep(2)
            connection.reset_input_buffer()

        self.connection = connection

    @staticmethod
    def list_ports():
        from serial.tools import list_ports

        return [
            {"device": port.device, "description": port.description}
            for port in list_ports.comports()
        ]

    def command(self, command):
        self.connection.write((command + "\n").encode("ascii"))
        self.connection.flush()

        deadline = time.monotonic() + 5

        while time.monotonic() < deadline:
            response = (
                self.connection.readline()
                .decode("ascii", errors="replace")
                .strip()
            )

            if not response:
                continue

            if response == "READY,BranchLab,1":
                continue

            if response.startswith("ERROR,"):
                raise RuntimeError(response)

            return response

        raise TimeoutError(f"No Arduino response to command: {command}")


    def ping(self):
        self.connection.reset_input_buffer()
        response = self.command("PING")

        if response != "PONG,BranchLab,1":
            raise RuntimeError(f"Unexpected response: {response}")

        return response


    def reset(self, predictor="two_bit"):
        try:
            mode = PREDICTORS[predictor.lower()]
        except KeyError:
            raise ValueError(
                f"Unknown predictor {predictor!r}. "
                f"Choose from: {', '.join(PREDICTORS)}"
            ) from None

        response = self.command(f"RESET,{mode}")

        if response != f"OK,RESET,{mode}":
            raise RuntimeError(f"Unexpected reset response: {response}")

        return response

    def predict(self):
        response = self.command("PREDICT")
        parts = response.split(",")

        if len(parts) != 4 or parts[0] != "PREDICTION" or parts[2] != "STATE":
            raise RuntimeError(f"Invalid prediction response: {response}")

        prediction = int(parts[1])

        if prediction not in (0, 1):
            raise RuntimeError(f"Invalid prediction data: {response}")

        return {"prediction": prediction, "state": int(parts[3])}

    def leds(self, perceptron, adaptive, hysteresis, meta):
        """Send four software predictions to Arduino.

        Arduino reads physical FSM t2, drives all five LEDs (D8–D12 Option A),
        and returns the FSM result.  This sets the prediction handshake so that
        update() can follow immediately.

        Returns {"fsm_pred": 0|1, "fsm_state": int}.
        """
        for name, val in (
            ("perceptron", perceptron),
            ("adaptive", adaptive),
            ("hysteresis", hysteresis),
            ("meta", meta),
        ):
            if val not in (0, 1):
                raise ValueError(f"{name} prediction must be 0 or 1, got {val!r}")

        response = self.command(f"LEDS,{perceptron},{adaptive},{hysteresis},{meta}")
        parts = response.split(",")

        if (
            len(parts) != 5
            or parts[0] != "LEDS_OK"
            or parts[1] != "FSM_PRED"
            or parts[3] != "FSM_STATE"
        ):
            raise RuntimeError(f"Invalid LEDS response: {response}")

        fsm_pred = int(parts[2])
        if fsm_pred not in (0, 1):
            raise RuntimeError(f"Invalid FSM prediction in LEDS response: {response}")

        return {"fsm_pred": fsm_pred, "fsm_state": int(parts[4])}

    def update(self, actual):
        if actual not in (0, 1):
            raise ValueError("Actual outcome must be 0 or 1")

        response = self.command(f"UPDATE,{actual}")
        parts = response.split(",")

        if (
            len(parts) < 7
            or parts[0] != "UPDATED"
            or parts[1] != "STATE"
            or parts[3] != "TOTAL"
            or parts[5] != "ERRORS"
        ):
            raise RuntimeError(f"Invalid update response: {response}")

        result = {
            "state": int(parts[2]),
            "total_predictions": int(parts[4]),
            "total_errors": int(parts[6]),
        }

        # Optional KEY,VALUE pairs (physical FSM): ACTUAL and BEFORE.
        extras = parts[7:]

        if len(extras) % 2:
            raise RuntimeError(f"Invalid update response: {response}")

        for key, value in zip(extras[::2], extras[1::2]):
            if key == "ACTUAL":
                result["actual"] = int(value)
            elif key == "BEFORE":
                result["state_before"] = int(value)
            else:
                raise RuntimeError(f"Invalid update response: {response}")

        return result

    def status(self):
        response = self.command("STATUS")
        parts = response.split(",")

        if len(parts) != 5 or parts[0] != "STATUS":
            raise RuntimeError(f"Invalid status response: {response}")

        return {
            "predictor": parts[1],
            "state": int(parts[2]),
            "total_predictions": int(parts[3]),
            "total_errors": int(parts[4]),
        }

    def close(self):
        if self.connection.is_open:
            self.connection.close()

    def __enter__(self):
        return self

    def __exit__(self, exc_type, exc_value, traceback):
        self.close()
