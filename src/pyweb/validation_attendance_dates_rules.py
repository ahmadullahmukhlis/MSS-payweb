"""Validate attendance entries against working weeks and consecutive-day limits. Use these rule factories in FormRequest schemas."""
from .validation import Rule
from datetime import date
from collections import Counter


def _parse(value):
    if type(value) is not list or not 1 <= len(value) <= 366:
        return None
    try:
        parsed = [date.fromisoformat(s) for s in value]
    except (ValueError, TypeError):
        return None
    if any(d.isoformat() != s for d, s in zip(parsed, value)):
        return None
    return parsed


def maximum_streak(maximum):
    def check(value, _data):
        x = _parse(value)
        if x is None:
            return False
        ordered = sorted(set(x))
        run = 1
        for a, b in zip(ordered, ordered[1:]):
            run = run + 1 if (b - a).days == 1 else 1
            if run > maximum:
                return False
        return maximum >= 1

    return Rule(check, "Invalid maximum streak.")


def weekly_cap(maximum):
    def check(value, _data):
        x = _parse(value)
        if x is None:
            return False
        return max(Counter(d.isocalendar()[:2] for d in x).values()) <= maximum

    return Rule(check, "Invalid weekly cap.")


def working_dates(weekdays, holidays=()):
    def check(value, _data):
        x = _parse(value)
        if x is None:
            return False
        return all(d.weekday() in weekdays and d.isoformat() not in holidays for d in x)

    return Rule(check, "Invalid working dates.")


def minimum_per_month(minimum):
    def check(value, _data):
        x = _parse(value)
        if x is None:
            return False
        return min(Counter((d.year,d.month) for d in set(x)).values()) >= minimum

    return Rule(check, "Invalid minimum per month.")


def full_weeks():
    def check(value, _data):
        x = _parse(value)
        if x is None:
            return False
        return len(x) == len(set(x)) and all(n == 7 for n in Counter(d.isocalendar()[:2] for d in x).values())

    return Rule(check, "Invalid full weeks.")
