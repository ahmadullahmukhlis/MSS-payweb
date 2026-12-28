"""Check ordered work segments for rest, overtime, minimum duration and span. Use the returned Rule objects in FormRequest field lists."""

from .validation import Rule


def _parse(value):
    if type(value) is not list or not 1 <= len(value) <= 1000:
        return None
    for pair in value:
        if type(pair) is not list or len(pair) != 2 or not all(type(n) is int and abs(n) < 2**63 for n in pair):
            return None
        a, b = pair
        if not (a < b):
            return None
    if any(a[1] > b[0] for a, b in zip(value, value[1:])):
        return None
    return value


def minimum_rest(minutes):
    def check(value, _data):
        item = _parse(value)
        if item is None:
            return False
        return all(y[0] - x[1] >= minutes for x, y in zip(item, item[1:]))

    return Rule(check, "Invalid minimum rest.")


def paid_duration(minimum, maximum):
    def check(value, _data):
        item = _parse(value)
        if item is None:
            return False
        return minimum <= sum(b - a for a, b in item) <= maximum

    return Rule(check, "Invalid paid duration.")


def duty_span(limit):
    def check(value, _data):
        item = _parse(value)
        if item is None:
            return False
        return item[-1][1] - item[0][0] <= limit

    return Rule(check, "Invalid duty span.")


def continuous_duty(limit, qualifying_rest):
    def check(value, _data):
        item = _parse(value)
        if item is None:
            return False
        start, previous = item[0]
        for a, b in item:
            if a - previous >= qualifying_rest:
                start = a
            if b - start > limit:
                return False
            previous = b
        return True

    return Rule(check, "Invalid continuous duty.")


def night_minutes(start, end, limit):
    def check(value, _data):
        item = _parse(value)
        if item is None:
            return False
        return sum(max(0, min(b, end) - max(a, start)) for a, b in item) <= limit

    return Rule(check, "Invalid night minutes.")
