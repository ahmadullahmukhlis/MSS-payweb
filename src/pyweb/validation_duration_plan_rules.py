"""Validate ISO duration sequences for timed workflows. Use these rule factories in FormRequest schemas."""
from .validation import Rule
from decimal import Decimal, DecimalException
from .validation_duration_iso_subset import duration_parse


def _parse(value):
    if not isinstance(value, list) or not 1 <= len(value) <= 256:
        return None
    if not all(isinstance(s, str) and len(s) <= 24 for s in value):
        return None
    try:
        durations = [duration_parse(s) for s in value]
        return durations if all(d <= 10**9 and d.as_tuple().exponent >= -6 for d in durations) else None
    except (ValueError, DecimalException):
        return None


def elapsed_cap(seconds):
    limit = Decimal(str(seconds))

    def check(value, _data):
        x = _parse(value)
        if x is None:
            return False
        return sum(x) <= limit

    return Rule(check, "Invalid elapsed cap.")


def step_resolution(seconds):
    step = Decimal(str(seconds))
    if not Decimal("0.000001") <= step <= 10**9:
        raise ValueError("Invalid resolution")

    def check(value, _data):
        x = _parse(value)
        if x is None:
            return False
        return all(d % step == 0 for d in x)

    return Rule(check, "Invalid step resolution.")


def stage_bounds(bounds):
    bounds = tuple((Decimal(str(lo)), Decimal(str(hi))) for lo, hi in bounds)
    if any(not lo.is_finite() or not hi.is_finite() or not 0 <= lo <= hi for lo, hi in bounds):
        raise ValueError("Invalid stage bounds")

    def check(value, _data):
        x = _parse(value)
        if x is None:
            return False
        return len(bounds) == len(x) and all(lo <= d <= hi for d, (lo, hi) in zip(x, bounds))

    return Rule(check, "Invalid stage bounds.")


def increasing_waits():
    def check(value, _data):
        x = _parse(value)
        if x is None:
            return False
        return all(a < b for a, b in zip(x, x[1:]))

    return Rule(check, "Invalid increasing waits.")


def deadline_reserve(deadline, reserve):
    deadline, reserve = Decimal(str(deadline)), Decimal(str(reserve))
    if not deadline.is_finite() or not reserve.is_finite() or not 0 <= reserve <= deadline:
        raise ValueError("Invalid deadline or reserve")

    def check(value, _data):
        x = _parse(value)
        if x is None:
            return False
        return sum(x) + reserve <= deadline and all(d > 0 for d in x)

    return Rule(check, "Invalid deadline reserve.")
