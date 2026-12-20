"""All-or-nothing validation of record inventories."""
from collections.abc import Mapping
from itertools import islice
from .validation_collections import required_keys, allowed_keys


def admit_records(records, *, required, allowed, identity, maximum=1000, validators=None):
    if type(maximum) is not int or not 1 <= maximum <= 10000:
        raise ValueError("Invalid record limit")
    required, allowed = frozenset(required), frozenset(allowed)
    validators = {} if validators is None else dict(validators)
    if not required <= allowed or identity not in required or not validators.keys() <= allowed:
        raise ValueError("Invalid record policy")
    if any(not callable(check) for check in validators.values()):
        raise TypeError("Expected field validator")
    rows = list(islice(records, maximum + 1))
    if len(rows) > maximum:
        raise ValueError("Record limit exceeded")
    result, seen = [], set()
    for index, row in enumerate(rows):
        if not isinstance(row, Mapping) or not required_keys(row, required) or not allowed_keys(row, allowed):
            raise ValueError(f"Invalid fields at row {index}")
        key = row[identity]
        if type(key) not in (str, int) or key == "" or key in seen:
            raise ValueError(f"Invalid identity at row {index}")
        for field, check in validators.items():
            if field in row and not check(row[field]):
                raise ValueError(f"Invalid field at row {index}")
        seen.add(key)
        result.append(dict(row))
    return result
