"""Check graph adjacency matrices before relationship imports. Use these rule factories in FormRequest schemas."""
from .validation import Rule
from .collection_bounded_matrix import IntegerMatrix


def _parse(value):
    if type(value) is not list or not 1 <= len(value) <= 256 or not all(type(r) is list and r for r in value):
        return None
    try:
        matrix = IntegerMatrix(value)
        return matrix if matrix.shape()[0] == matrix.shape()[1] else None
    except ValueError:
        return None


def symmetric():
    def check(value, _data):
        x = _parse(value)
        if x is None:
            return False
        return x.rows() == tuple(zip(*x.rows()))

    return Rule(check, "Invalid symmetric.")


def loop_free():
    def check(value, _data):
        x = _parse(value)
        if x is None:
            return False
        return all(row[i] == 0 for i, row in enumerate(x.rows()))

    return Rule(check, "Invalid loop free.")


def degree_limit(limit):
    def check(value, _data):
        x = _parse(value)
        if x is None:
            return False
        return all(sum(n != 0 for n in row) <= limit for row in x.rows())

    return Rule(check, "Invalid degree limit.")


def connected_from(start=0):
    def check(value, _data):
        x = _parse(value)
        if x is None:
            return False
        if not 0 <= start < x.shape()[0]:
            return False
        stack = [start]
        seen = {start}
        while stack:
            for i, weight in enumerate(x.row(stack.pop())):
                if weight and i not in seen:
                    stack.append(i)
                    seen.add(i)
        return len(seen) == x.shape()[0]

    return Rule(check, "Invalid connected from.")


def forward_edges():
    def check(value, _data):
        x = _parse(value)
        if x is None:
            return False
        return all(not any(row[:i+1]) for i, row in enumerate(x.rows()))

    return Rule(check, "Invalid forward edges.")
