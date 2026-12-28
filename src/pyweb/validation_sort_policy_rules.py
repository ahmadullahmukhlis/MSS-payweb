"""Validate API ordering against cursor and index policies. Use the returned Rule objects in FormRequest field lists."""
from .api_sort_parameters import parse_sort


from .validation import Rule


def _parse(value, allowed):
    try:
        return parse_sort(value, allowed) or None
    except ValueError:
        return None


def stable_tail(allowed, field, descending=False):
    allowed = frozenset(allowed)

    def check(value, _data):
        item = _parse(value, allowed)
        if item is None:
            return False
        return item[-1].name == field and item[-1].descending is descending

    return Rule(check, "Invalid stable tail.")


def index_prefix(allowed, index):
    allowed = frozenset(allowed)

    def check(value, _data):
        item = _parse(value, allowed)
        if item is None:
            return False
        return tuple(f.name for f in item) == tuple(index[:len(item)])

    return Rule(check, "Invalid index prefix.")


def direction_budget(allowed, maximum):
    allowed = frozenset(allowed)

    def check(value, _data):
        item = _parse(value, allowed)
        if item is None:
            return False
        return sum(a.descending != b.descending for a, b in zip(item, item[1:])) <= maximum

    return Rule(check, "Invalid direction budget.")


def ascending_only(allowed, fields):
    allowed = frozenset(allowed)

    def check(value, _data):
        item = _parse(value, allowed)
        if item is None:
            return False
        return not any(f.descending and f.name in fields for f in item)

    return Rule(check, "Invalid ascending only.")


def precedence(allowed, parent, child):
    allowed = frozenset(allowed)

    def check(value, _data):
        item = _parse(value, allowed)
        if item is None:
            return False
        names = [f.name for f in item]
        return child not in names or parent in names[:names.index(child)]

    return Rule(check, "Invalid precedence.")
