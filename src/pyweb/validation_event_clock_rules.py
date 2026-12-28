"""Validate timestamp streams across offsets and event windows. Use these rule factories in FormRequest schemas."""
from .validation import Rule
from datetime import datetime, timezone


def _parse(value):
    if type(value) is not list or not 1 <= len(value) <= 1000:
        return None
    try:
        times = [datetime.fromisoformat(s) for s in value]
        if any(t.utcoffset() is None for t in times):
            return None
        return [t.astimezone(timezone.utc) for t in times]
    except (ValueError, TypeError, OverflowError):
        return None


def distinct_instants():
    def check(value, _data):
        x = _parse(value)
        if x is None:
            return False
        return len(set(x)) == len(x)

    return Rule(check, "Invalid distinct instants.")


def clock_skew(seconds):
    def check(value, _data):
        x = _parse(value)
        if x is None:
            return False
        return all((a-b).total_seconds() <= seconds for a, b in zip(x, x[1:]))

    return Rule(check, "Invalid clock skew.")


def one_utc_day():
    def check(value, _data):
        x = _parse(value)
        if x is None:
            return False
        return len({t.date() for t in x}) == 1

    return Rule(check, "Invalid one utc day.")


def aligned_seconds(period):
    if period <= 0:
        raise ValueError("Invalid period")

    def check(value, _data):
        x = _parse(value)
        if x is None:
            return False
        return all(not t.microsecond and (t.hour*3600 + t.minute*60 + t.second) % period == 0 for t in x)

    return Rule(check, "Invalid aligned seconds.")


def rolling_limit(count, seconds):
    if type(count) is not int or min(count, seconds) <= 0:
        raise ValueError("Invalid window")

    def check(value, _data):
        x = _parse(value)
        if x is None:
            return False
        ordered = sorted(x)
        return all((b-a).total_seconds() >= seconds for a, b in zip(ordered, ordered[count:]))

    return Rule(check, "Invalid rolling limit.")
