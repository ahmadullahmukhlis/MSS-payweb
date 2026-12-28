"""Check weighted scoring payloads and influence limits. Use the returned Rule objects in FormRequest field lists."""

from .validation import Rule


def _parse(value):
    if type(value) is not list or not 1 <= len(value) <= 1000:
        return None
    for pair in value:
        if type(pair) is not list or len(pair) != 2 or not all(type(n) is int and abs(n) < 2**63 for n in pair):
            return None
        a, b = pair
        if not (b > 0):
            return None
    return value


def weight_total(total):
    def check(value, _data):
        item = _parse(value)
        if item is None:
            return False
        return sum(w for _, w in item) == total

    return Rule(check, "Invalid weight total.")


def weighted_floor(minimum):
    def check(value, _data):
        item = _parse(value)
        if item is None:
            return False
        return sum((score - minimum) * w for score, w in item) >= 0

    return Rule(check, "Invalid weighted floor.")


def influence_limit(percent):
    def check(value, _data):
        item = _parse(value)
        if item is None:
            return False
        return max(w for _, w in item) * 100 <= percent * sum(w for _, w in item)

    return Rule(check, "Invalid influence limit.")


def passing_weight(score, minimum):
    def check(value, _data):
        item = _parse(value)
        if item is None:
            return False
        return sum(w for s, w in item if s >= score) >= minimum

    return Rule(check, "Invalid passing weight.")


def weighted_variance(maximum):
    def check(value, _data):
        item = _parse(value)
        if item is None:
            return False
        total = sum(w for _, w in item)
        first = sum(s * w for s, w in item)
        second = sum(s * s * w for s, w in item)
        return second * total - first * first <= maximum * total * total

    return Rule(check, "Invalid weighted variance.")
