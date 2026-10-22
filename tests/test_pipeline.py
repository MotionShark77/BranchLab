import pytest

from pipeline import estimate_pipeline_performance


def test_pipeline_without_mispredictions():
    result = estimate_pipeline_performance(
        total_instructions=10000,
        branch_count=1000,
        mispredictions=0
    )

    assert result["base_cycles"] == 10000
    assert result["penalty_cycles"] == 0
    assert result["total_cycles"] == 10000
    assert result["effective_cpi"] == 1.0


def test_pipeline_with_mispredictions():
    result = estimate_pipeline_performance(
        total_instructions=10000,
        branch_count=1000,
        mispredictions=200,
        misprediction_penalty=3
    )

    assert result["penalty_cycles"] == 600
    assert result["total_cycles"] == 10600
    assert result["effective_cpi"] == 1.06


def test_pipeline_rejects_invalid_instruction_count():
    with pytest.raises(ValueError):
        estimate_pipeline_performance(
            total_instructions=0,
            branch_count=0,
            mispredictions=0
        )


def test_pipeline_rejects_too_many_mispredictions():
    with pytest.raises(ValueError):
        estimate_pipeline_performance(
            total_instructions=100,
            branch_count=10,
            mispredictions=11
        )


def test_pipeline_rejects_negative_penalty():
    with pytest.raises(ValueError):
        estimate_pipeline_performance(
            total_instructions=100,
            branch_count=10,
            mispredictions=2,
            misprediction_penalty=-1
        )
