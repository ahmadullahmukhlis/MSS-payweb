"""Validate feature variant weights and rollout transitions. Use these rule factories in FormRequest schemas."""
from .validation import Rule


def _parse(value):
    if type(value) is not list or not 1 <= len(value) <= 500:
        return None
    result = []
    for row in value:
        if type(row) is not dict or not {"variant", "weight"}.issubset(row):
            return None
        variant, weight = row["variant"], row["weight"]
        if type(variant) is not str or not 1 <= len(variant.strip()) <= 128:
            return None
        if type(weight) is not int or abs(weight) >= 2**63:
            return None
        if not (0 <= weight <= 10000):
            return None
        result.append((variant, weight))
    return result


def complete_split():
    def check(value, _data):
        x = _parse(value)
        if x is None:
            return False
        return len(dict(x)) == len(x) and sum(n for _, n in x) == 10000

    return Rule(check, "Invalid complete split.")


def control_floor(control, minimum):
    def check(value, _data):
        x = _parse(value)
        if x is None:
            return False
        return dict(x).get(control, -1) >= minimum and len(dict(x)) == len(x)

    return Rule(check, "Invalid control floor.")


def change_budget(previous, maximum):
    def check(value, _data):
        x = _parse(value)
        if x is None:
            return False
        weights = dict(x)
        return len(weights) == len(x) and sum(abs(weights.get(k, 0) - previous.get(k, 0)) for k in set(weights).union(previous)) <= maximum

    return Rule(check, "Invalid change budget.")


def active_variants(low, high):
    def check(value, _data):
        x = _parse(value)
        if x is None:
            return False
        return len(dict(x)) == len(x) and low <= len({k for k, w in x if w > 0}) <= high

    return Rule(check, "Invalid active variants.")


def pinned_variants(pinned):
    def check(value, _data):
        x = _parse(value)
        if x is None:
            return False
        return len(dict(x)) == len(x) and all(dict(x).get(k) == v for k, v in pinned.items())

    return Rule(check, "Invalid pinned variants.")
