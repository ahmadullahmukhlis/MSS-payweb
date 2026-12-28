"""Validate local shift windows and overnight clock arithmetic. Use the returned Rule objects in FormRequest field lists."""
import re


from .validation import Rule


def _parse(value):
    if not isinstance(value, str) or not re.fullmatch(r"(?:[01][0-9]|2[0-3]):[0-5][0-9]", value):
        return None
    return int(value[:2]) * 60 + int(value[3:])


def _clock(text):
    minute = _parse(text)
    if minute is None:
        raise ValueError("Expected HH:MM")
    return minute


def in_shift(opens, closes):
    start = _clock(opens)
    span = (_clock(closes) - start) % 1440
    if not span:
        raise ValueError("Empty shift")

    def check(value, _data):
        item = _parse(value)
        if item is None:
            return False
        return (item - start) % 1440 < span

    return Rule(check, "Invalid in shift.")


def slot_grid(anchor, minutes):
    start = _clock(anchor)
    if type(minutes) is not int or not 1 <= minutes <= 1440:
        raise ValueError("Invalid grid")

    def check(value, _data):
        item = _parse(value)
        if item is None:
            return False
        return (item - start) % 1440 % minutes == 0

    return Rule(check, "Invalid slot grid.")


def minimum_break(previous_end, minutes):
    end = _clock(previous_end)
    if not 0 < minutes < 1440:
        raise ValueError("Invalid break")

    def check(value, _data):
        item = _parse(value)
        if item is None:
            return False
        return (item - end) % 1440 >= minutes

    return Rule(check, "Invalid minimum break.")


def fits_before_close(opens, closes, duration):
    start = _clock(opens)
    span = (_clock(closes) - start) % 1440
    if not 0 < duration <= span:
        raise ValueError("Invalid duration")

    def check(value, _data):
        item = _parse(value)
        if item is None:
            return False
        return 0 < (item - start) % 1440 + duration <= span

    return Rule(check, "Invalid fits before close.")


def outside_blackouts(windows):
    blocked = [(_clock(a), (_clock(b) - _clock(a)) % 1440) for a, b in windows]
    if any(not span for _, span in blocked):
        raise ValueError("Empty blackout")

    def check(value, _data):
        item = _parse(value)
        if item is None:
            return False
        return all((item - start) % 1440 >= span for start, span in blocked)

    return Rule(check, "Invalid outside blackouts.")
