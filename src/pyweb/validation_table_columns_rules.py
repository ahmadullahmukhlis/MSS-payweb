"""Validate persisted DataTable column sizes and visibility. Use these rule factories in FormRequest schemas."""
from .validation import Rule


def _parse(value):
    if type(value) is not list or not 1 <= len(value) <= 500:
        return None
    result = []
    for row in value:
        if type(row) is not dict or not {"field", "width"}.issubset(row):
            return None
        field, width = row["field"], row["width"]
        if type(field) is not str or not 1 <= len(field.strip()) <= 128:
            return None
        if type(width) is not int or abs(width) >= 2**63:
            return None
        if not (width >= 0):
            return None
        result.append((field, width))
    return result


def layout_width(maximum):
    def check(value, _data):
        x = _parse(value)
        if x is None:
            return False
        return sum(n for _, n in x) <= maximum

    return Rule(check, "Invalid layout width.")


def column_widths(limits):
    def check(value, _data):
        x = _parse(value)
        if x is None:
            return False
        return all(k in limits and (n == 0 or limits[k][0] <= n <= limits[k][1]) for k, n in x)

    return Rule(check, "Invalid column widths.")


def pinned_prefix(pinned):
    def check(value, _data):
        x = _parse(value)
        if x is None:
            return False
        visible = [k for k, w in x if w]
        return visible[:len(pinned)] == list(pinned)

    return Rule(check, "Invalid pinned prefix.")


def visible_groups(groups):
    def check(value, _data):
        x = _parse(value)
        if x is None:
            return False
        visible = {k for k, w in x if w}
        return all(not visible.intersection(group) or visible.issuperset(group) for group in groups)

    return Rule(check, "Invalid visible groups.")


def layout_inventory(expected):
    def check(value, _data):
        x = _parse(value)
        if x is None:
            return False
        return len(x) == len(set(expected)) and set(dict(x)) == set(expected)

    return Rule(check, "Invalid layout inventory.")
