# BranchLab

A Python-based branch prediction simulator for exploring dynamic branch prediction algorithms and evaluating their performance across different branch-outcome workloads.

## Current Features

- Two-bit saturating-counter branch predictor
- Branch prediction simulator
- Synthetic workload generation
- Benchmarking across multiple workload patterns
- Automated testing with pytest

## Workloads

The project currently supports:

- Always Taken
- Always Not Taken
- Alternating outcomes
- Loop-like outcomes
- Reproducible random outcomes

## Project Structure

```text
BranchLab/
├── predictors.py
├── simulator.py
├── workloads.py
├── benchmark.py
├── main.py
└── tests/
    ├── test_predictors.py
    ├── test_simulator.py
    ├── test_workloads.py
    └── test_benchmark.py
```

## Requirements

- Python 3
- pytest
- matplotlib

## Setup

Create a virtual environment:

```bash
python3 -m venv .venv
source .venv/bin/activate
```

Install the dependencies:

```bash
python -m pip install pytest matplotlib
```

## Run the Project

```bash
python main.py
```

## Run Tests

```bash
python -m pytest -v
```

## Current Status

The initial two-bit predictor, simulator, workload generator, and benchmark engine have been implemented.

The current test suite contains 19 passing tests.

## Planned Improvements

- Perceptron-based branch prediction
- Accuracy visualization
- Pipeline misprediction penalty analysis
- Arduino integration
- Physical digital logic implementation
- Comparative performance experiments

## Disclaimer

This is an educational computer architecture project. Hardware integration and planned features are works in progress.
