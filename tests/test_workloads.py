import pytest

from workloads import (
    always_taken,
    always_not_taken,
    alternating,
    loop_like,
    random_workload,
)


def test_always_taken():
    assert always_taken(4) == [1, 1, 1, 1]


def test_always_not_taken():
    assert always_not_taken(3) == [0, 0, 0]


def test_alternating():
    assert alternating(6) == [0, 1, 0, 1, 0, 1]


def test_loop_like():
    assert loop_like(4, 2) == [1, 1, 1, 0, 1, 1, 1, 0]


def test_loop_like_rejects_invalid_iterations():
    with pytest.raises(ValueError):
        loop_like(0)


def test_random_workload_is_reproducible():
    assert random_workload(10) == random_workload(10)


def test_zero_length_random_workload():
    assert random_workload(0) == []
