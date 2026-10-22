import pytest

from pipeline_report import generate_pipeline_report


def test_pipeline_report_calculates_penalty():
    results = {
        "Two-Bit Counter": {
            "Alternating": {
                "total": 1000,
                "mispredictions": 500,
            }
        }
    }

    report = generate_pipeline_report(results)

    metrics = report["Two-Bit Counter"]["Alternating"]

    assert metrics["instructions"] == 10000
    assert metrics["penalty_cycles"] == 1500
    assert metrics["total_cycles"] == 11500
    assert metrics["effective_cpi"] == 1.15


def test_pipeline_report_handles_zero_branches():
    results = {
        "Two-Bit Counter": {
            "Empty": {
                "total": 0,
                "mispredictions": 0,
            }
        }
    }

    report = generate_pipeline_report(results)

    assert report["Two-Bit Counter"]["Empty"] is None


def test_pipeline_report_rejects_invalid_instruction_ratio():
    with pytest.raises(ValueError):
        generate_pipeline_report(
            {},
            instructions_per_branch=0,
        )
