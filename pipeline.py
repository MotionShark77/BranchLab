def estimate_pipeline_performance(
    total_instructions,
    branch_count,
    mispredictions,
    base_cpi=1.0,
    misprediction_penalty=3
):
    if total_instructions < 1:
        raise ValueError("Instruction count must be positive")

    if branch_count < 0 or branch_count > total_instructions:
        raise ValueError("Invalid branch count")

    if mispredictions < 0 or mispredictions > branch_count:
        raise ValueError("Invalid misprediction count")

    if base_cpi <= 0:
        raise ValueError("Base CPI must be positive")

    if misprediction_penalty < 0:
        raise ValueError("Penalty cannot be negative")

    base_cycles = total_instructions * base_cpi

    penalty_cycles = (
        mispredictions * misprediction_penalty
    )

    total_cycles = base_cycles + penalty_cycles

    effective_cpi = total_cycles / total_instructions

    return {
        "instructions": total_instructions,
        "branches": branch_count,
        "mispredictions": mispredictions,
        "base_cycles": base_cycles,
        "penalty_cycles": penalty_cycles,
        "total_cycles": total_cycles,
        "effective_cpi": effective_cpi,
    }
