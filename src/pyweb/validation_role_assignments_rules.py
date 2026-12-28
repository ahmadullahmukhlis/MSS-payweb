"""Validate proposed role assignments for separation of duties. Use these rule factories in FormRequest schemas."""
from .validation import Rule
from collections import Counter


def _parse(value):
    if type(value) is not list or not 1 <= len(value) <= 500:
        return None
    result = []
    for row in value:
        if type(row) is not dict or not {"member", "role"}.issubset(row):
            return None
        member, role = row["member"], row["role"]
        if type(member) is not str or not 1 <= len(member.strip()) <= 128:
            return None
        if type(role) is not str or not 1 <= len(role.strip()) <= 128:
            return None
        if not (True):
            return None
        result.append((member, role))
    return result


def incompatible_roles(conflicts):
    def check(value, _data):
        x = _parse(value)
        if x is None:
            return False
        assigned = {}
        for user, role in x:
            assigned.setdefault(user, set()).add(role)
        return all(not set(pair) <= roles for roles in assigned.values() for pair in conflicts)

    return Rule(check, "Invalid incompatible roles.")


def prerequisites(requires):
    def check(value, _data):
        x = _parse(value)
        if x is None:
            return False
        pairs = set(x)
        return all((user, parent) in pairs for user, role in x for parent in requires.get(role, ()))

    return Rule(check, "Invalid prerequisites.")


def role_capacity(limits):
    def check(value, _data):
        x = _parse(value)
        if x is None:
            return False
        counts = Counter(set(x))
        totals = Counter(role for _, role in counts)
        return all(n <= limits.get(k, 0) for k, n in totals.items())

    return Rule(check, "Invalid role capacity.")


def minimum_owners(owner, minimum):
    def check(value, _data):
        x = _parse(value)
        if x is None:
            return False
        return len({u for u, r in x if r == owner}) >= minimum

    return Rule(check, "Invalid minimum owners.")


def forbid_self_assignment(actor, restricted):
    def check(value, _data):
        x = _parse(value)
        if x is None:
            return False
        return not any(u == actor and r in restricted for u, r in x)

    return Rule(check, "Invalid forbid self assignment.")
