import time

import serial
from serial.tools import list_ports


PREDICTORS = {
    "two_bit": "TWO_BIT",
    "perceptron": "PERCEPTRON",
    "adaptive": "ADAPTIVE",
    "hysteresis": "HYSTERESIS",
    "meta": "META",
}


class BranchLabSerialClient:
    def __init__(self, port, baudrate=9600, timeout=2):
        self.connection = serial.Serial(
            port=port,
            baudrate=baudrate,
            timeout=timeout,
        )
        time.sleep(2)
        self.connection.reset_input_buffer()

    @staticmethod
    def list_ports():
        return [
            {
                "device": port.device,
                "description": port.description,
            }
            for port in list_ports.comports()
        ]

    def command(self, command):
        self.connection.write((command + "\n").encode("ascii"))
        self.connection.flush()

        response = self.connection.readline().decode(
            "ascii", errors="replace"
        ).strip()

        if not response:
            raise TimeoutError(
                f"No Arduino response to command: {command}"
            )

        if response.startswith("ERROR,"):
            raise RuntimeError(response)

        return response

    def ping(self):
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
        expected = f"OK,RESET,{mode}"

        if response != expected:
            raise RuntimeError(f"Unexpected reset response: {response}")

        return response

    def reset_two_bit(self):
        return self.reset("two_bit")

    def predict(self):
        response = self.command("PREDICT")
        parts = response.split(",")

        if len(parts) != 4 or parts[0] != "PREDICTION":
            raise RuntimeError(f"Invalid prediction response: {response}")

        prediction = int(parts[1])
        state = int(parts[3])

        if prediction not in (0, 1):
            raise RuntimeError(f"Invalid prediction data: {response}")

        return {"prediction": prediction, "state": state}

    def update(self, actual):
        if actual not in (0, 1):
            raise ValueError("Actual outcome must be 0 or 1")

        response = self.command(f"UPDATE,{actual}")
        parts = response.split(",")

        if (
            len(parts) != 7
            or parts[0] != "UPDATED"
            or parts[1] != "STATE"
            or parts[3] != "TOTAL"
            or parts[5] != "ERRORS"
        ):
            raise RuntimeError(f"Invalid update response: {response}")

        return {
            "state": int(parts[2]),
            "total_predictions": int(parts[4]),
            "total_errors": int(parts[6]),
        }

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
