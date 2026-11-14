def loop_workload(iterations=8):
    if not isinstance(iterations, int) or isinstance(iterations, bool) or iterations < 1:
        raise ValueError("Iterations must be a positive integer.")

    return [1] * (iterations - 1) + [0]


def alternating_workload(length=20):
    if not isinstance(length, int) or isinstance(length, bool) or length < 1:
        raise ValueError("Length must be a positive integer.")

    return [i % 2 for i in range(length)]


def mostly_not_taken_workload(length=20):
    if not isinstance(length, int) or isinstance(length, bool) or length < 1:
        raise ValueError("Length must be a positive integer.")

    return [0] * (length - 1) + [1]


def nested_loop_workload(outer_iterations=3, inner_iterations=4):
    if (
        not isinstance(outer_iterations, int)
        or isinstance(outer_iterations, bool)
        or outer_iterations < 1
    ):
        raise ValueError("Outer iterations must be a positive integer.")

    if (
        not isinstance(inner_iterations, int)
        or isinstance(inner_iterations, bool)
        or inner_iterations < 1
    ):
        raise ValueError("Inner iterations must be a positive integer.")

    trace = []

    for _ in range(outer_iterations):
        trace.extend([1] * (inner_iterations - 1))
        trace.append(0)

    trace.extend([1] * (outer_iterations - 1))
    trace.append(0)

    return trace

def _check_length(length):
    if not isinstance(length, int) or isinstance(length, bool) or length < 1:
        raise ValueError("Length must be a positive integer.")


def always_taken_workload(length=20):
    _check_length(length)
    return [1] * length


def always_not_taken_workload(length=20):
    _check_length(length)
    return [0] * length


def mostly_taken_workload(length=20):
    """Mirror of mostly_not_taken_workload: all Taken except the last branch."""
    _check_length(length)
    return [1] * (length - 1) + [0]


def random_workload(length=20, seed=0, taken_probability=0.5):
    """Reproducible random trace: the same (length, seed, probability) always
    gives the same list. Uses a private random.Random, not the global RNG."""
    import random

    _check_length(length)
    if isinstance(seed, bool) or not isinstance(seed, int):
        raise ValueError("Seed must be an integer.")
    if not isinstance(taken_probability, (int, float)) or isinstance(taken_probability, bool) \
            or not 0.0 <= taken_probability <= 1.0:
        raise ValueError("Taken probability must be between 0 and 1.")

    rng = random.Random(seed)
    return [1 if rng.random() < taken_probability else 0 for _ in range(length)]


def repeating_pattern_workload(length=20, pattern=(1, 1, 0, 1, 0, 0)):
    """Repeat ``pattern`` (a sequence of 0/1) until ``length`` outcomes."""
    _check_length(length)
    pattern = list(pattern)
    if not pattern or any(
        isinstance(p, bool) or not isinstance(p, int) or p not in (0, 1) for p in pattern
    ):
        raise ValueError("Pattern must be a non-empty sequence of 0 and 1.")

    return [pattern[i % len(pattern)] for i in range(length)]
