# BranchLab Hardware Integration

## Overview

The Arduino Uno runs the branch-prediction firmware.
Python generates workloads, communicates with the Arduino over USB serial,
and records experiment results.

## Requirements

- Arduino Uno
- Arduino IDE
- Python virtual environment
- pySerial

Install pySerial:

    python -m pip install pyserial

## Upload firmware

1. Open arduino/branchlab_predictor/branchlab_predictor.ino in Arduino IDE.
2. Select Arduino Uno.
3. Select the correct USB port.
4. Verify and upload the sketch.
5. Close Serial Monitor before running Python experiments.

## Find the serial port

    python -c "from hardware.serial_client import BranchLabSerialClient; print(BranchLabSerialClient.list_ports())"

## Run an experiment

Replace the port below with the port reported on your computer.

    python -m hardware.hardware_experiment --port /dev/cu.usbmodemXXXX --predictor two_bit --workload alternating --length 20

Other tested predictor identifiers:

- perceptron
- adaptive
- hysteresis
- meta

Example:

    python -m hardware.hardware_experiment --port /dev/cu.usbmodemXXXX --predictor meta --workload changing_bias --length 100

Results are written to hardware/results.json, which is excluded from Git.

## Tests

    python -m pytest -q

## Validation note

Successful experiment execution verifies the serial integration and firmware
response path. Exact algorithmic equivalence between each Arduino predictor
and its Python counterpart requires separate prediction-by-prediction tests.
