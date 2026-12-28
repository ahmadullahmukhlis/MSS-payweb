"""Check ordered meter readings for outages, resets, spikes and stale values. Use the returned Rule objects in FormRequest field lists."""

from .validation import Rule


def _parse(value):
    if type(value) is not list or not 1 <= len(value) <= 1000:
        return None
    for pair in value:
        if type(pair) is not list or len(pair) != 2 or not all(type(n) is int and abs(n) < 2**63 for n in pair):
            return None
        a, b = pair
        if not (b >= 0):
            return None
    if any(x[0] >= y[0] for x, y in zip(value, value[1:])):
        return None
    return value


def sampling_gap(maximum):
    def check(value, _data):
        item = _parse(value)
        if item is None:
            return False
        return all(b[0] - a[0] <= maximum for a, b in zip(item, item[1:]))

    return Rule(check, "Invalid sampling gap.")


def reset_budget(maximum):
    def check(value, _data):
        item = _parse(value)
        if item is None:
            return False
        return sum(b[1] < a[1] for a, b in zip(item, item[1:])) <= maximum

    return Rule(check, "Invalid reset budget.")


def rate_ceiling(maximum):
    def check(value, _data):
        item = _parse(value)
        if item is None:
            return False
        return all(abs(b[1] - a[1]) <= maximum * (b[0] - a[0]) for a, b in zip(item, item[1:]))

    return Rule(check, "Invalid rate ceiling.")


def net_increase(low, high):
    def check(value, _data):
        item = _parse(value)
        if item is None:
            return False
        return low <= item[-1][1] - item[0][1] <= high

    return Rule(check, "Invalid net increase.")


def flatline_limit(maximum):
    def check(value, _data):
        item = _parse(value)
        if item is None:
            return False
        start, last = item[0]
        for t, v in item[1:]:
            if v != last:
                start, last = t, v
            if t - start > maximum:
                return False
        return True

    return Rule(check, "Invalid flatline limit.")
