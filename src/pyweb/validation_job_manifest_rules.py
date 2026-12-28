"""Enforce queue-specific admission and batch execution budgets. Use these rule factories in FormRequest schemas."""
from .validation import Rule


def _parse(value):
    if type(value) is not list or not 1 <= len(value) <= 500:
        return None
    result = []
    for row in value:
        if type(row) is not dict or not {"queue", "attempts", "timeout"}.issubset(row):
            return None
        queue, attempts, timeout = row["queue"], row["attempts"], row["timeout"]
        if type(queue) is not str or not 1 <= len(queue.strip()) <= 128:
            return None
        if type(attempts) is not int or abs(attempts) >= 2**63:
            return None
        if type(timeout) is not int or abs(timeout) >= 2**63:
            return None
        if not (attempts > 0 and timeout > 0):
            return None
        result.append((queue, attempts, timeout))
    return result


def allowed_runtime(limits):
    def check(value, _data):
        x = _parse(value)
        if x is None:
            return False
        return all(t <= limits.get(q, 0) for q, _, t in x)

    return Rule(check, "Invalid allowed runtime.")


def worst_case(seconds):
    def check(value, _data):
        x = _parse(value)
        if x is None:
            return False
        return sum(a * t for _, a, t in x) <= seconds

    return Rule(check, "Invalid worst case.")


def lease_margin(leases, margin):
    def check(value, _data):
        x = _parse(value)
        if x is None:
            return False
        return all(t + margin < leases.get(q, 0) for q, _, t in x)

    return Rule(check, "Invalid lease margin.")


def retry_volume(limit):
    def check(value, _data):
        x = _parse(value)
        if x is None:
            return False
        return sum(a - 1 for _, a, _ in x) <= limit

    return Rule(check, "Invalid retry volume.")


def queue_mix(queue, percent):
    def check(value, _data):
        x = _parse(value)
        if x is None:
            return False
        total = sum(a*t for _, a, t in x)
        return sum(a*t for q, a, t in x if q == queue) * 100 <= percent * total

    return Rule(check, "Invalid queue mix.")
