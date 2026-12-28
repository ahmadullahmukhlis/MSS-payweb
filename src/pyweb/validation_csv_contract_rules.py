"""Check CSV imports for spreadsheet risks, keys and column contracts. Use these rule factories in FormRequest schemas."""
from .validation import Rule
import csv
from .csv_records import read_records
from .csv_spreadsheet_safety import cell_risky


def _parse(value):
    if not isinstance(value, str) or len(value) > 65536:
        return None
    try:
        value.encode("utf-8")
        return read_records(value) or None
    except (ValueError, csv.Error):
        return None


def header_order(columns):
    columns = tuple(columns)

    def check(value, _data):
        x = _parse(value)
        if x is None:
            return False
        return tuple(x[0]) == tuple(columns)

    return Rule(check, "Invalid header order.")


def unique_columns(keys):
    keys = tuple(keys)

    def check(value, _data):
        x = _parse(value)
        if x is None:
            return False
        return all(k in x[0] for k in keys) and len({tuple(r[k].strip() for k in keys) for r in x}) == len(x)

    return Rule(check, "Invalid unique columns.")


def safe_cells():
    def check(value, _data):
        x = _parse(value)
        if x is None:
            return False
        return not any(map(cell_risky, x[0])) and not any(cell_risky(v) for row in x for v in row.values())

    return Rule(check, "Invalid safe cells.")


def populated_columns(columns):
    columns = tuple(columns)

    def check(value, _data):
        x = _parse(value)
        if x is None:
            return False
        return all(r.get(k, "").strip() for r in x for k in columns)

    return Rule(check, "Invalid populated columns.")


def cell_budget(maximum):
    def check(value, _data):
        x = _parse(value)
        if x is None:
            return False
        return all(len(v.encode("utf-8")) <= maximum for r in x for v in r.values())

    return Rule(check, "Invalid cell budget.")
