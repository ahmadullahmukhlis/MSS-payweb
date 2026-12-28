"""Check dynamic form rows and responsive span constraints. Use these rule factories in FormRequest schemas."""
from .validation import Rule
from collections import Counter


def _parse(value):
    if type(value) is not list or not 1 <= len(value) <= 500:
        return None
    result = []
    for row in value:
        if type(row) is not dict or not {"row", "span"}.issubset(row):
            return None
        row, span = row["row"], row["span"]
        if type(row) is not int or abs(row) >= 2**63:
            return None
        if type(span) is not int or abs(span) >= 2**63:
            return None
        if not (row >= 0 and span > 0):
            return None
        result.append((row, span))
    return result


def row_capacity(columns):
    def check(value, _data):
        x = _parse(value)
        if x is None:
            return False
        totals = Counter()
        for key, size in x:
            totals[key] += size
        return max(totals.values()) <= columns

    return Rule(check, "Invalid row capacity.")


def grid_order():
    def check(value, _data):
        x = _parse(value)
        if x is None:
            return False
        return x[0][0] == 0 and all(b[0] - a[0] in (0,1) for a, b in zip(x, x[1:]))

    return Rule(check, "Invalid grid order.")


def field_density(maximum):
    def check(value, _data):
        x = _parse(value)
        if x is None:
            return False
        return max(Counter(k for k, _ in x).values()) <= maximum

    return Rule(check, "Invalid field density.")


def exact_rows(required, columns):
    def check(value, _data):
        x = _parse(value)
        if x is None:
            return False
        totals = Counter()
        for k, s in x:
            totals[k] += s
        return all(totals[k] == columns for k in required)

    return Rule(check, "Invalid exact rows.")


def responsive_scale(source, target):
    if min(source, target) <= 0:
        raise ValueError("Invalid scale")

    def check(value, _data):
        x = _parse(value)
        if x is None:
            return False
        return all(n * target % source == 0 for _, n in x)

    return Rule(check, "Invalid responsive scale.")
