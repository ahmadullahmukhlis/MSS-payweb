"""Validate ordered stock changes with balance limits and reconciliation. Use the returned Rule objects in FormRequest field lists."""
from itertools import accumulate


from .validation import Rule


def _parse(value):
    if type(value) is not list or not 1 <= len(value) <= 1000:
        return None
    if not all(type(n) is int and abs(n) < 2**63 and (n != 0) for n in value):
        return None
    return value


def never_negative(opening):
    def check(value, _data):
        item = _parse(value)
        if item is None:
            return False
        return min(accumulate(item, initial=opening)) >= 0

    return Rule(check, "Invalid never negative.")


def within_capacity(opening, capacity):
    def check(value, _data):
        item = _parse(value)
        if item is None:
            return False
        return max(accumulate(item, initial=opening)) <= capacity

    return Rule(check, "Invalid within capacity.")


def closing_balance(opening, closing):
    def check(value, _data):
        item = _parse(value)
        if item is None:
            return False
        return opening + sum(item) == closing

    return Rule(check, "Invalid closing balance.")


def turnover_limit(limit):
    def check(value, _data):
        item = _parse(value)
        if item is None:
            return False
        return sum(map(abs, item)) <= limit

    return Rule(check, "Invalid turnover limit.")


def outbound_run(limit):
    def check(value, _data):
        item = _parse(value)
        if item is None:
            return False
        run = 0
        for n in item:
            run = run - n if n < 0 else 0
            if run > limit:
                return False
        return True

    return Rule(check, "Invalid outbound run.")
