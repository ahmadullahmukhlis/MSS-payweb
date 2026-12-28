"""Validate model output distributions and decision confidence. Use these rule factories in FormRequest schemas."""
from .validation import Rule
from math import isfinite, fsum
from .ai_vector_unit_normalization import vector_values


def _parse(value):
    if type(value) is not list or not 1 <= len(value) <= 4096:
        return None
    try:
        data = vector_values(value, dimension=len(value))
        if all(0 <= n <= 1 for n in data) and abs(fsum(data) - 1) <= 1e-8:
            return data
    except (ValueError, OverflowError):
        pass
    return None


def simplex(classes):
    def check(value, _data):
        x = _parse(value)
        if x is None:
            return False
        return len(x) == classes

    return Rule(check, "Invalid simplex.")


def decision_margin(minimum):
    def check(value, _data):
        x = _parse(value)
        if x is None:
            return False
        scores = sorted(x, reverse=True)
        return len(scores) > 1 and scores[0] - scores[1] >= minimum

    return Rule(check, "Invalid decision margin.")


def top_mass(count, minimum):
    def check(value, _data):
        x = _parse(value)
        if x is None:
            return False
        return 1 <= count <= len(x) and fsum(sorted(x, reverse=True)[:count]) >= minimum

    return Rule(check, "Invalid top mass.")


def entropy_limit(maximum):
    def check(value, _data):
        x = _parse(value)
        if x is None:
            return False
        from math import log2
        return -fsum(p * log2(p) for p in x if p > 0) <= maximum

    return Rule(check, "Invalid entropy limit.")


def expected_class(index):
    def check(value, _data):
        x = _parse(value)
        if x is None:
            return False
        return 0 <= index < len(x) and x[index] == max(x) and x.count(x[index]) == 1

    return Rule(check, "Invalid expected class.")
