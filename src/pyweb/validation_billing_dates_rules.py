"""Enforce recurring calendar billing dates including leap years. Use these rule factories in FormRequest schemas."""
from .validation import Rule
from datetime import date
from .calendar_periods import month_end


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


def month_end_series():
    def check(value, _data):
        x = _parse(value)
        if x is None:
            return False
        return all(month_end(day) == day for day in x)

    return Rule(check, "Invalid month end series.")


def monthly_cadence(step=1):
    def check(value, _data):
        x = _parse(value)
        if x is None:
            return False
        months = [d.year * 12 + d.month for d in x]
        return all(b - a == step for a, b in zip(months, months[1:]))

    return Rule(check, "Invalid monthly cadence.")


def clamped_anchor(anchor):
    if not 1 <= anchor <= 31:
        raise ValueError("Invalid anchor")

    def check(value, _data):
        x = _parse(value)
        if x is None:
            return False
        return all(d.day == min(anchor, month_end(d).day) for d in x)

    return Rule(check, "Invalid clamped anchor.")


def one_per_quarter():
    def check(value, _data):
        x = _parse(value)
        if x is None:
            return False
        return len({(d.year, (d.month-1)//3) for d in x}) == len(x)

    return Rule(check, "Invalid one per quarter.")


def same_fiscal_year(first_month):
    if not 1 <= first_month <= 12:
        raise ValueError("Invalid start month")

    def check(value, _data):
        x = _parse(value)
        if x is None:
            return False
        return len({d.year - (d.month < first_month) for d in x}) == 1

    return Rule(check, "Invalid same fiscal year.")
