"""Validate workflow histories and terminal state requirements. Use these rule factories in FormRequest schemas."""
from .validation import Rule


def _parse(value):
    if type(value) is not list or not 1 <= len(value) <= 500:
        return None
    result = []
    for row in value:
        if type(row) is not dict or not {"state", "time"}.issubset(row):
            return None
        state, time = row["state"], row["time"]
        if type(state) is not str or not 1 <= len(state.strip()) <= 128:
            return None
        if type(time) is not int or abs(time) >= 2**63:
            return None
        if not (time >= 0):
            return None
        result.append((state, time))
    return result


def transitions(allowed):
    def check(value, _data):
        x = _parse(value)
        if x is None:
            return False
        return all(b[0] in allowed.get(a[0], ()) for a, b in zip(x, x[1:]))

    return Rule(check, "Invalid transitions.")


def terminal_last(terminal):
    def check(value, _data):
        x = _parse(value)
        if x is None:
            return False
        return x[-1][0] in terminal and all(k not in terminal for k, _ in x[:-1])

    return Rule(check, "Invalid terminal last.")


def dwell_limit(limits):
    def check(value, _data):
        x = _parse(value)
        if x is None:
            return False
        return all(0 <= b[1] - a[1] <= limits.get(a[0], -1) for a, b in zip(x, x[1:]))

    return Rule(check, "Invalid dwell limit.")


def milestones(stages):
    def check(value, _data):
        x = _parse(value)
        if x is None:
            return False
        events = iter(k for k, _ in x)
        return all(k in events for k in stages)

    return Rule(check, "Invalid milestones.")


def reentry_budget(target, maximum):
    def check(value, _data):
        x = _parse(value)
        if x is None:
            return False
        visits = sum(k == target and (i == 0 or x[i-1][0] != k) for i, (k, _) in enumerate(x))
        return visits <= maximum

    return Rule(check, "Invalid reentry budget.")
