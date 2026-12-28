"""Prevent recurring resource booking conflicts and invalid shifts. Use these rule factories in FormRequest schemas."""
from .validation import Rule
from collections import Counter


def _parse(value):
    if type(value) is not list or not 1 <= len(value) <= 500:
        return None
    result = []
    for row in value:
        if type(row) is not dict or not {"resource", "start", "end"}.issubset(row):
            return None
        resource, start, end = row["resource"], row["start"], row["end"]
        if type(resource) is not str or not 1 <= len(resource.strip()) <= 128:
            return None
        if type(start) is not int or abs(start) >= 2**63:
            return None
        if type(end) is not int or abs(end) >= 2**63:
            return None
        if not (0 <= start < end <= 1440):
            return None
        result.append((resource, start, end))
    return result


def per_resource_overlap():
    def check(value, _data):
        x = _parse(value)
        if x is None:
            return False
        last = {}
        for k, a, b in sorted(x):
            if a < last.get(k, a):
                return False
            last[k] = b
        return True

    return Rule(check, "Invalid per resource overlap.")


def daily_quota(limits):
    def check(value, _data):
        x = _parse(value)
        if x is None:
            return False
        totals = Counter()
        for k, a, b in x:
            totals[k] += b - a
        return all(v <= limits.get(k, 0) for k, v in totals.items())

    return Rule(check, "Invalid daily quota.")


def slot_alignment(step):
    if type(step) is not int or step < 1:
        raise ValueError("Invalid slot size")

    def check(value, _data):
        x = _parse(value)
        if x is None:
            return False
        return all(a % step == b % step == 0 for _, a, b in x)

    return Rule(check, "Invalid slot alignment.")


def opening_hours(hours):
    def check(value, _data):
        x = _parse(value)
        if x is None:
            return False
        return all(any(lo <= a < b <= hi for lo, hi in hours.get(k, ())) for k, a, b in x)

    return Rule(check, "Invalid opening hours.")


def blocked_periods(blocked):
    def check(value, _data):
        x = _parse(value)
        if x is None:
            return False
        return all(b <= lo or a >= hi for k, a, b in x for lo, hi in blocked.get(k, ()))

    return Rule(check, "Invalid blocked periods.")
