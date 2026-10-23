# BranchLab

BranchLab is a Python-based branch prediction simulator for exploring dynamic branch prediction algorithms, adaptive predictor selection, and performance across different branch-outcome workloads.

The project compares conventional prediction techniques with adaptive and meta-learning-based selection strategies.

## Features

- Two-bit saturating-counter branch prediction
- Perceptron-based branch prediction
- Adaptive branch prediction
- Hysteresis-based predictor switching
- Meta-Perceptron predictor selection
- Synthetic branch workload generation
- Reproducible workload evaluation
- Transition adaptation experiments
- Predictor switching and cooldown experiments
- Automated testing with pytest

## Implemented Predictors

| Predictor | Description |
|---|---|
| Two-Bit Counter | Uses a two-bit saturating counter to predict branch outcomes. |
| Perceptron | Uses weighted branch history to learn and predict outcomes. |
| Adaptive Predictor | Implements adaptive branch prediction using the project's existing selection logic. |
| Hysteresis Predictor | Selects between the Two-Bit Counter and Perceptron using recent prediction errors and switching thresholds. |
| Meta-Perceptron | Uses a learned linear scoring mechanism and recent prediction statistics to select between base predictors. |

## Workloads

The project evaluates predictors using several synthetic workload patterns:

- Always Taken
- Always Not Taken
- Alternating outcomes
- Loop-like outcomes
- Random 50/50 outcomes
- Changing-bias outcomes
- Phase-based transitions between branch patterns

## Experiments

### 1. Generalization Experiment

Evaluates predictors across multiple workload types using repeated runs and random seeds.

Reported metrics include:

- Mean prediction accuracy
- Standard deviation
- Mean misprediction count
- Mean predictor-switch count

### 2. Transition Adaptation Experiment

Evaluates prediction performance across a sequence of changing branch patterns.

The experiment reports:

- Overall accuracy
- Total mispredictions
- Predictor switches
- Errors within selected windows after transitions

### 3. Cooldown Experiment

Evaluates how switching cooldown settings affect Meta-Perceptron prediction accuracy, error counts, and switching frequency.

## Requirements

- Python 3
- pytest

The experiments use Python's standard library and the project's local modules. Install matplotlib separately if you use plotting functionality.

## Setup

Clone the repository and enter the project directory:

```bash
git clone https://github.com/MotionShark77/BranchLab.git
cd BranchLab
```

Create and activate a virtual environment:

```bash
python3 -m venv .venv
source .venv/bin/activate
```

Install pytest:

```bash
python -m pip install pytest
```

## Run the Project

Run the main simulator:

```bash
python main.py
```

Run the generalization experiment:

```bash
python generalization_experiment.py
```

Run the transition adaptation experiment:

```bash
python transition_adaptation_experiment.py
```

Run the cooldown experiment:

```bash
python cooldown_experiment.py
```

Run the hysteresis comparison, if needed:

```bash
python hysteresis_experiment.py
```

## Run Tests

Run the complete test suite:

```bash
python -m pytest -v
```

Or use a concise summary:

```bash
python -m pytest -q
```

At the latest recorded checkpoint, **88 tests passed**. Run the test suite again to verify the current result after subsequent changes.

## Current Experimental Findings

In the recorded 800-branch transition experiment:

| Predictor | Accuracy | Mispredictions |
|---|---:|---:|
| Two-Bit Counter | 86.75% | 106 |
| Perceptron | 99.00% | 8 |
| Adaptive Predictor | 98.88% | 9 |
| Hysteresis Predictor | 98.38% | 13 |
| Meta-Perceptron | 98.38% | 13 |

These figures apply to the specific transition sequence used in that experiment. They should not be interpreted as universal performance guarantees.

Results depend on workload composition, predictor configuration, and the evaluation methodology. The Meta-Perceptron and other switching strategies do not outperform the Perceptron on every workload.

## Project Structure

The repository includes the predictor implementations, simulator, workload generator, benchmark code, experiment scripts, and automated tests.

Additional experiment and test files may be added as development continues.

## Limitations and Future Work

Potential extensions include:

- Prediction accuracy visualization
- Pipeline misprediction penalty analysis
- More workload patterns and parameter sweeps
- Further evaluation of predictor-selection strategies
- Arduino integration
- Physical digital-logic implementation

Hardware integration is not claimed as complete unless supported by a working implementation and corresponding tests.

## Disclaimer

BranchLab is an educational computer architecture project intended to study branch prediction and compare algorithmic approaches through simulation.
