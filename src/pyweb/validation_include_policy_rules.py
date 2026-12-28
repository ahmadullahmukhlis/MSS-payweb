"""Constrain related resource expansion and loading costs. Use the returned Rule objects in FormRequest field lists."""
from .api_resource_includes import parse_includes


from .validation import Rule


def _parse(value, allowed):
    try:
        return parse_includes(value, allowed)
    except ValueError:
        return None


def root_limit(allowed, maximum):
    allowed = frozenset(allowed)

    def check(value, _data):
        item = _parse(value, allowed)
        if item is None:
            return False
        return len({path.split(".")[0] for path in item}) <= maximum

    return Rule(check, "Invalid root limit.")


def explicit_parents(allowed):
    allowed = frozenset(allowed)

    def check(value, _data):
        item = _parse(value, allowed)
        if item is None:
            return False
        return all("." not in path or path.rsplit(".", 1)[0] in item for path in item)

    return Rule(check, "Invalid explicit parents.")


def leaf_only(allowed):
    allowed = frozenset(allowed)

    def check(value, _data):
        item = _parse(value, allowed)
        if item is None:
            return False
        return not any(a.startswith(b + ".") for a in item for b in item)

    return Rule(check, "Invalid leaf only.")


def expansion_cost(allowed, costs, maximum):
    allowed = frozenset(allowed)

    def check(value, _data):
        item = _parse(value, allowed)
        if item is None:
            return False
        paths = {".".join(p.split(".")[:i]) for p in item for i in range(1, len(p.split(".")) + 1)}
        return all(p in costs for p in paths) and sum(costs[p] for p in paths) <= maximum

    return Rule(check, "Invalid expansion cost.")


def branch_width(allowed, root, maximum):
    allowed = frozenset(allowed)

    def check(value, _data):
        item = _parse(value, allowed)
        if item is None:
            return False
        prefix = root + "."
        branches = {p[len(prefix):].split(".")[0] for p in item if p.startswith(prefix)}
        return len(branches) <= maximum

    return Rule(check, "Invalid branch width.")
