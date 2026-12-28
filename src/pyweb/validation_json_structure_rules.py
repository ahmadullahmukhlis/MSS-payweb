"""Validate strict JSON document shape and aggregate limits. Use the returned Rule objects in FormRequest field lists."""
from .json_serialization import strict_loads


from .validation import Rule


def _parse(value):
    if not isinstance(value, str):
        return None
    try:
        doc = strict_loads(value, max_bytes=65536, max_depth=32)
    except (ValueError, RecursionError):
        return None
    return doc if type(doc) is dict else None


def _walk(doc):
    stack = [doc]
    while stack:
        node = stack.pop()
        yield node
        if isinstance(node, list):
            stack.extend(node)
        elif isinstance(node, dict):
            stack.extend(node.values())


def node_budget(maximum):
    def check(value, _data):
        item = _parse(value)
        if item is None:
            return False
        return sum(1 for _ in _walk(item)) <= maximum

    return Rule(check, "Invalid node budget.")


def array_width(maximum):
    def check(value, _data):
        item = _parse(value)
        if item is None:
            return False
        return all(len(n) <= maximum for n in _walk(item) if type(n) is list)

    return Rule(check, "Invalid array width.")


def text_budget(maximum):
    def check(value, _data):
        item = _parse(value)
        if item is None:
            return False
        return sum(len(n.encode("utf-8")) for n in _walk(item) if type(n) is str) <= maximum

    return Rule(check, "Invalid text budget.")


def forbidden_keys(keys):
    blocked = frozenset(keys)

    def check(value, _data):
        item = _parse(value)
        if item is None:
            return False
        return all(blocked.isdisjoint(n) for n in _walk(item) if type(n) is dict)

    return Rule(check, "Invalid forbidden keys.")


def unique_folded_keys():
    def check(value, _data):
        item = _parse(value)
        if item is None:
            return False
        return all(len({k.casefold() for k in n}) == len(n) for n in _walk(item) if type(n) is dict)

    return Rule(check, "Invalid unique folded keys.")
