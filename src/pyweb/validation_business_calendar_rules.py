"""Enforce business-day calendars and settlement cutoffs. Use the returned Rule objects in FormRequest field lists."""
from datetime import date, timedelta


from .validation import Rule


def _parse(value):
    if not isinstance(value, str) or len(value) != 10:
        return None
    try:
        day = date.fromisoformat(value)
        return day if day.isoformat() == value else None
    except ValueError:
        return None


def _open(day, closed):
    return day.weekday() < 5 and day.isoformat() not in closed


def working_day(holidays=()):
    closed = frozenset(holidays)

    def check(value, _data):
        item = _parse(value)
        if item is None:
            return False
        return _open(item, closed)

    return Rule(check, "Invalid working day.")


def first_workday(holidays=()):
    closed = frozenset(holidays)

    def check(value, _data):
        item = _parse(value)
        if item is None:
            return False
        return _open(item, closed) and not any(
            _open(item.replace(day=d), closed) for d in range(1, item.day))

    return Rule(check, "Invalid first workday.")


def last_workday(holidays=()):
    closed = frozenset(holidays)

    def check(value, _data):
        item = _parse(value)
        if item is None:
            return False
        from calendar import monthrange
        return _open(item, closed) and not any(
            _open(item.replace(day=d), closed) for d in range(item.day + 1, monthrange(item.year, item.month)[1] + 1))

    return Rule(check, "Invalid last workday.")


def workday_notice(reference, minimum, holidays=()):
    start = date.fromisoformat(reference)
    closed = frozenset(holidays)
    if type(minimum) is not int or not 1 <= minimum <= 3660:
        raise ValueError("Invalid notice")

    def check(value, _data):
        item = _parse(value)
        if item is None:
            return False
        span = (item - start).days
        return 0 < span <= 3660 and _open(item, closed) and sum(
            _open(start + timedelta(days=i), closed) for i in range(1, span + 1)) >= minimum

    return Rule(check, "Invalid workday notice.")


def nth_workday(rank, holidays=()):
    closed = frozenset(holidays)
    if type(rank) is not int or not 1 <= rank <= 23:
        raise ValueError("Invalid business day")

    def check(value, _data):
        item = _parse(value)
        if item is None:
            return False
        return _open(item, closed) and sum(_open(item.replace(day=d), closed) for d in range(1, item.day + 1)) == rank

    return Rule(check, "Invalid nth workday.")
