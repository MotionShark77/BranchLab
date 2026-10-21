import random


def always_taken(length):
    return [1] * length


def always_not_taken(length):
    return [0] * length


def alternating(length):
    return [i % 2 for i in range(length)]


def loop_like(iterations, repetitions=1):
    if iterations < 1 or repetitions < 0:
        raise ValueError("Invalid loop parameters")

    pattern = [1] * (iterations - 1) + [0]
    return pattern * repetitions


def random_workload(length, seed=42):
    rng = random.Random(seed)
    return [rng.randint(0, 1) for _ in range(length)]
