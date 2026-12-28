"""Validate journal batches by account and signed minor units. Use these rule factories in FormRequest schemas."""
from .validation import Rule
from collections import Counter


def _parse(value):
    if type(value) is not list or not 1 <= len(value) <= 500:
        return None
    result = []
    for row in value:
        if type(row) is not dict or not {"account", "debit", "credit"}.issubset(row):
            return None
        account, debit, credit = row["account"], row["debit"], row["credit"]
        if type(account) is not str or not 1 <= len(account.strip()) <= 128:
            return None
        if type(debit) is not int or abs(debit) >= 2**63:
            return None
        if type(credit) is not int or abs(credit) >= 2**63:
            return None
        if not (min(debit, credit) >= 0):
            return None
        result.append((account, debit, credit))
    return result


def balanced():
    def check(value, _data):
        x = _parse(value)
        if x is None:
            return False
        return sum(d - c for _, d, c in x) == 0

    return Rule(check, "Invalid balanced.")


def one_sided():
    def check(value, _data):
        x = _parse(value)
        if x is None:
            return False
        return all((d > 0) != (c > 0) for _, d, c in x)

    return Rule(check, "Invalid one sided.")


def distinct_sides():
    def check(value, _data):
        x = _parse(value)
        if x is None:
            return False
        return {a for a, d, _ in x if d}.isdisjoint(a for a, _, c in x if c)

    return Rule(check, "Invalid distinct sides.")


def account_limits(limits):
    def check(value, _data):
        x = _parse(value)
        if x is None:
            return False
        net = Counter()
        for a, d, c in x:
            net[a] += d - c
        return all(abs(n) <= limits.get(k, -1) for k, n in net.items())

    return Rule(check, "Invalid account limits.")


def control_total(expected):
    def check(value, _data):
        x = _parse(value)
        if x is None:
            return False
        return sum(d for _, d, _ in x) == sum(c for _, _, c in x) == expected

    return Rule(check, "Invalid control total.")
