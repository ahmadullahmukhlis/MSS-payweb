"""Check NDJSON imports for row shape, identifiers, sequence and record budgets. Use the returned Rule objects in FormRequest field lists."""
from .json_serialization import strict_loads


from .validation import Rule


def _parse(value):
    if type(value) is not str or len(value) > 65536:
        return None
    lines = value.removesuffix("\n").split("\n")
    if len(lines) > 1000:
        return None
    try:
        rows = [strict_loads(line, max_bytes=16384, max_depth=16) for line in lines]
    except (ValueError, RecursionError):
        return None
    return rows if all(type(r) is dict for r in rows) else None


def uniform_columns():
    def check(value, _data):
        item = _parse(value)
        if item is None:
            return False
        return all(row.keys() == item[0].keys() for row in item)

    return Rule(check, "Invalid uniform columns.")


def sequence_column(key, start):
    def check(value, _data):
        item = _parse(value)
        if item is None:
            return False
        return all(type(row.get(key)) is int and row[key] == i for i, row in enumerate(item, start))

    return Rule(check, "Invalid sequence column.")


def row_limit(maximum):
    def check(value, _data):
        item = _parse(value)
        if item is None:
            return False
        return len(item) <= maximum

    return Rule(check, "Invalid row limit.")


def column_types(schema):
    def check(value, _data):
        item = _parse(value)
        if item is None:
            return False
        return all(k in row and type(row[k]) is t for row in item for k, t in schema.items())

    return Rule(check, "Invalid column types.")


def single_partition(key):
    def check(value, _data):
        item = _parse(value)
        if item is None:
            return False
        return type(item[0].get(key)) is str and all(r.get(key) == item[0][key] for r in item)

    return Rule(check, "Invalid single partition.")
