"""Shared input validation for the Phase 4 predictors."""


def check_outcome(actual):
    """Return ``actual`` if it is the int 0 or 1, else raise ValueError."""
    if isinstance(actual, bool) or not isinstance(actual, int) or actual not in (0, 1):
        raise ValueError("Actual outcome must be 0 or 1.")
    return actual


def check_int(value, name, minimum):
    if isinstance(value, bool) or not isinstance(value, int) or value < minimum:
        raise ValueError(f"{name} must be an integer >= {minimum}.")
    return value
