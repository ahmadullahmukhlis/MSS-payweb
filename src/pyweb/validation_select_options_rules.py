"""Validate grouped multiselect option lists and pinned selections. Use these rule factories in FormRequest schemas."""
from .validation import Rule
from collections import Counter


def _parse(value):
    if type(value) is not list or not 1 <= len(value) <= 500:
        return None
    result = []
    for row in value:
        if type(row) is not dict or not {"group", "key"}.issubset(row):
            return None
        group, key = row["group"], row["key"]
        if type(group) is not str or not 1 <= len(group.strip()) <= 128:
            return None
        if type(key) is not str or not 1 <= len(key.strip()) <= 128:
            return None
        if not (True):
            return None
        result.append((group, key))
    return result


def group_sizes(caps):
    def check(value, _data):
        x = _parse(value)
        if x is None:
            return False
        counts = Counter(g for g, _ in x)
        return all(n <= caps.get(k, 0) for k, n in counts.items())

    return Rule(check, "Invalid group sizes.")


def single_group_per_key():
    def check(value, _data):
        x = _parse(value)
        if x is None:
            return False
        by_key = {k:g for g, k in x}
        return all(by_key[k] == g for g, k in x)

    return Rule(check, "Invalid single group per key.")


def grouped_order():
    def check(value, _data):
        x = _parse(value)
        if x is None:
            return False
        from itertools import groupby
        groups = [g for g, _ in groupby(x, key=lambda r: r[0])]
        return len(groups) == len(set(groups))

    return Rule(check, "Invalid grouped order.")


def selected_available(selected):
    def check(value, _data):
        x = _parse(value)
        if x is None:
            return False
        return set(selected).issubset(k for _, k in x)

    return Rule(check, "Invalid selected available.")


def group_membership(catalog):
    def check(value, _data):
        x = _parse(value)
        if x is None:
            return False
        return all(k in catalog.get(g, ()) for g, k in x)

    return Rule(check, "Invalid group membership.")
