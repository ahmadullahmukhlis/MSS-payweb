"""Check half-open range coverage, separation and overlap limits. Use the returned Rule objects in FormRequest field lists."""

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
    return value


def disjoint():
    def check(value, _data):
        item = _parse(value)
        if item is None:
            return False
        ordered = sorted(item)
        return all(x[1] <= y[0] for x, y in zip(ordered, ordered[1:]))

    return Rule(check, "Invalid disjoint.")


def exact_partition(low, high):
    def check(value, _data):
        item = _parse(value)
        if item is None:
            return False
        item = sorted(item)
        return item[0][0] == low and item[-1][1] == high and all(x[1] == y[0] for x, y in zip(item, item[1:]))

    return Rule(check, "Invalid exact partition.")


def peak_concurrency(maximum):
    def check(value, _data):
        item = _parse(value)
        if item is None:
            return False
        active = 0
        for _, delta in sorted(event for a, b in item for event in ((a, 1), (b, -1))):
            active += delta
            if active > maximum:
                return False
        return True

    return Rule(check, "Invalid peak concurrency.")


def union_budget(maximum):
    def check(value, _data):
        item = _parse(value)
        if item is None:
            return False
        used = 0
        end = min(a for a, _ in item)
        for a, b in sorted(item):
            used += max(0, b - max(a, end))
            end = max(end, b)
        return used <= maximum

    return Rule(check, "Invalid union budget.")


def required_coverage(low, high):
    if low >= high:
        raise ValueError("Invalid range")

    def check(value, _data):
        item = _parse(value)
        if item is None:
            return False
        cursor = low
        for a, b in sorted(item):
            if a <= cursor:
                cursor = max(cursor, b)
        return cursor >= high

    return Rule(check, "Invalid required coverage.")
