"""Validate submitted filter operators and query complexity. Use these rule factories in FormRequest schemas."""
from .validation import Rule


def _parse(value):
    if type(value) is not list or not 1 <= len(value) <= 500:
        return None
    result = []
    for row in value:
        if type(row) is not dict or not {"field", "operator"}.issubset(row):
            return None
        field, operator = row["field"], row["operator"]
        if type(field) is not str or not 1 <= len(field.strip()) <= 128:
            return None
        if type(operator) is not str or not 1 <= len(operator.strip()) <= 128:
            return None
        if not (True):
            return None
        result.append((field, operator))
    return result


def permitted_operators(operators):
    def check(value, _data):
        x = _parse(value)
        if x is None:
            return False
        return all(op in operators.get(k, ()) for k, op in x)

    return Rule(check, "Invalid permitted operators.")


def no_negated_pair(opposites):
    def check(value, _data):
        x = _parse(value)
        if x is None:
            return False
        terms = set(x)
        return not any((k, opposites.get(op)) in terms for k, op in x)

    return Rule(check, "Invalid no negated pair.")


def cost_ceiling(costs, limit):
    def check(value, _data):
        x = _parse(value)
        if x is None:
            return False
        return all(op in costs for _, op in x) and sum(costs[op] for _, op in x) <= limit

    return Rule(check, "Invalid cost ceiling.")


def complete_ranges(companions):
    def check(value, _data):
        x = _parse(value)
        if x is None:
            return False
        terms = set(x)
        return all((k, other) in terms for k, op in x for other in companions.get(op, ()))

    return Rule(check, "Invalid complete ranges.")


def indexed_anchor(indexed):
    def check(value, _data):
        x = _parse(value)
        if x is None:
            return False
        return any(k in indexed and op in ("eq", "in") for k, op in x)

    return Rule(check, "Invalid indexed anchor.")
