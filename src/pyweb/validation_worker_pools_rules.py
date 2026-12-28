"""Validate worker pool sizing and service coverage. Use these rule factories in FormRequest schemas."""
from .validation import Rule


def _parse(value):
    if type(value) is not list or not 1 <= len(value) <= 500:
        return None
    result = []
    for row in value:
        if type(row) is not dict or not {"queue", "minimum", "maximum"}.issubset(row):
            return None
        queue, minimum, maximum = row["queue"], row["minimum"], row["maximum"]
        if type(queue) is not str or not 1 <= len(queue.strip()) <= 128:
            return None
        if type(minimum) is not int or abs(minimum) >= 2**63:
            return None
        if type(maximum) is not int or abs(maximum) >= 2**63:
            return None
        if not (0 <= minimum <= maximum and maximum > 0):
            return None
        result.append((queue, minimum, maximum))
    return result


def capacity(slots):
    def check(value, _data):
        x = _parse(value)
        if x is None:
            return False
        return sum(hi for _, _, hi in x) <= slots

    return Rule(check, "Invalid capacity.")


def baseline(required):
    def check(value, _data):
        x = _parse(value)
        if x is None:
            return False
        return sum(lo for _, lo, _ in x) >= required

    return Rule(check, "Invalid baseline.")


def service_guarantee(queues):
    required = frozenset(queues)

    def check(value, _data):
        x = _parse(value)
        if x is None:
            return False
        return required.issubset(q for q, lo, _ in x if lo > 0)

    return Rule(check, "Invalid service guarantee.")


def elasticity(spare):
    def check(value, _data):
        x = _parse(value)
        if x is None:
            return False
        return sum(hi - lo for _, lo, hi in x) >= spare

    return Rule(check, "Invalid elasticity.")


def memory_limit(costs, budget):
    def check(value, _data):
        x = _parse(value)
        if x is None:
            return False
        return all(q in costs for q, _, _ in x) and sum(costs[q] * hi for q, _, hi in x) <= budget

    return Rule(check, "Invalid memory limit.")
