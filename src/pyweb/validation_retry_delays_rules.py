"""Validate worker retry plans against elapsed budgets, backoff and saturation policies. Use the returned Rule objects in FormRequest field lists."""

from .validation import Rule


def _parse(value):
    if type(value) is not list or not 1 <= len(value) <= 1000:
        return None
    if not all(type(n) is int and abs(n) < 2**63 and (n >= 0) for n in value):
        return None
    return value


def elapsed_budget(timeout, runtime):
    def check(value, _data):
        item = _parse(value)
        if item is None:
            return False
        return sum(item) + runtime * (len(item) + 1) <= timeout

    return Rule(check, "Invalid elapsed budget.")


def capped_exponential(factor, cap):
    def check(value, _data):
        item = _parse(value)
        if item is None:
            return False
        return all(b == min(cap, a * factor) for a, b in zip(item, item[1:])) and max(item) <= cap

    return Rule(check, "Invalid capped exponential.")


def no_acceleration():
    def check(value, _data):
        item = _parse(value)
        if item is None:
            return False
        return all(a <= b for a, b in zip(item, item[1:]))

    return Rule(check, "Invalid no acceleration.")


def minimum_cooldown(attempt, seconds):
    def check(value, _data):
        item = _parse(value)
        if item is None:
            return False
        return sum(item[:attempt]) >= seconds and len(item) >= attempt

    return Rule(check, "Invalid minimum cooldown.")


def burst_limit(retries, window):
    if not 1 <= retries <= 100:
        raise ValueError("Invalid retry count")

    def check(value, _data):
        item = _parse(value)
        if item is None:
            return False
        return all(sum(item[k:k + retries]) >= window for k in range(len(item) - retries + 1))

    return Rule(check, "Invalid burst limit.")
