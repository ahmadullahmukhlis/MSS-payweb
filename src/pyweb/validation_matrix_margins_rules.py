"""Check rectangular data imports against reconciliation totals. Use these rule factories in FormRequest schemas."""
from .validation import Rule
from .collection_bounded_matrix import IntegerMatrix


def _parse(value):
    if type(value) is not list or not 1 <= len(value) <= 256 or not all(type(r) is list and r for r in value):
        return None
    try:
        return IntegerMatrix(value)
    except ValueError:
        return None


def row_controls(expected):
    def check(value, _data):
        x = _parse(value)
        if x is None:
            return False
        return tuple(x.row_totals()) == tuple(expected)

    return Rule(check, "Invalid row controls.")


def column_controls(expected):
    def check(value, _data):
        x = _parse(value)
        if x is None:
            return False
        return tuple(x.column_totals()) == tuple(expected)

    return Rule(check, "Invalid column controls.")


def balanced_axes():
    def check(value, _data):
        x = _parse(value)
        if x is None:
            return False
        return x.shape()[0] == x.shape()[1] and tuple(x.row_totals()) == tuple(x.column_totals())

    return Rule(check, "Invalid balanced axes.")


def row_shares(total):
    def check(value, _data):
        x = _parse(value)
        if x is None:
            return False
        return all(min(row) >= 0 and sum(row) == total for row in x.rows())

    return Rule(check, "Invalid row shares.")


def subtotal_column():
    def check(value, _data):
        x = _parse(value)
        if x is None:
            return False
        return all(len(row) >= 2 and sum(row[:-1]) == row[-1] for row in x.rows())

    return Rule(check, "Invalid subtotal column.")
