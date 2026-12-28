"""Validate source-to-target field mappings for import jobs. Use these rule factories in FormRequest schemas."""
from .validation import Rule


def _parse(value):
    if not isinstance(value, dict) or not 1 <= len(value) <= 256:
        return None
    for k, v in value.items():
        if not isinstance(k, str) or not 1 <= len(k) <= 128 or not isinstance(v, str) or len(v) > 4096:
            return None
        if not (all(part.isidentifier() for part in v.split("."))):
            return None
    return value


def unique_targets():
    def check(value, _data):
        x = _parse(value)
        if x is None:
            return False
        return len({v.casefold() for v in x.values()}) == len(x)

    return Rule(check, "Invalid unique targets.")


def required_targets(required):
    required = tuple(required)

    def check(value, _data):
        x = _parse(value)
        if x is None:
            return False
        return set(required).issubset(x.values())

    return Rule(check, "Invalid required targets.")


def per_source(allowed):
    def check(value, _data):
        x = _parse(value)
        if x is None:
            return False
        return all(v in allowed.get(k, ()) for k, v in x.items())

    return Rule(check, "Invalid per source.")


def no_chained_renames():
    def check(value, _data):
        x = _parse(value)
        if x is None:
            return False
        return all(k == v or v not in x for k, v in x.items())

    return Rule(check, "Invalid no chained renames.")


def no_path_shadow():
    def check(value, _data):
        x = _parse(value)
        if x is None:
            return False
        return all(not b.startswith(a + ".") for a in x.values() for b in x.values())

    return Rule(check, "Invalid no path shadow.")
