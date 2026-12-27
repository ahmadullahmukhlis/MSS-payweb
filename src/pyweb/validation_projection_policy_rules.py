"""Enforce sparse resource projection costs and field dependencies. Use the returned Rule objects in FormRequest field lists."""
from .api_sparse_fieldsets import parse_fields


from .validation import Rule


def _parse(value, allowed):
    try:
        return parse_fields(value, allowed) or None
    except ValueError:
        return None


def projection_cost(allowed, costs, budget):
    allowed = frozenset(allowed)

    def check(value, _data):
        item = _parse(value, allowed)
        if item is None:
            return False
        return all(k in costs for k in item) and sum(costs[k] for k in item) <= budget

    return Rule(check, "Invalid projection cost.")


def inseparable(allowed, group):
    allowed = frozenset(allowed)

    def check(value, _data):
        item = _parse(value, allowed)
        if item is None:
            return False
        return set(item).isdisjoint(group) or set(group).issubset(item)

    return Rule(check, "Invalid inseparable.")


def exclusive_columns(allowed, group):
    allowed = frozenset(allowed)

    def check(value, _data):
        item = _parse(value, allowed)
        if item is None:
            return False
        return len(set(item).intersection(group)) <= 1

    return Rule(check, "Invalid exclusive columns.")


def requires_context(allowed, dependencies):
    allowed = frozenset(allowed)

    def check(value, _data):
        item = _parse(value, allowed)
        if item is None:
            return False
        return all(set(dependencies.get(k, ())).issubset(item) for k in item)

    return Rule(check, "Invalid requires context.")


def field_order(allowed, canonical):
    allowed = frozenset(allowed)

    def check(value, _data):
        item = _parse(value, allowed)
        if item is None:
            return False
        order = [k for k in canonical if k in item]
        return tuple(order) == item

    return Rule(check, "Invalid field order.")
