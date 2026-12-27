"""Check directed dependency graphs before scheduling. Use the returned Rule objects in FormRequest field lists."""

from .validation import Rule


def _parse(value):
    if type(value) is not list or not 1 <= len(value) <= 1000:
        return None
    for pair in value:
        if type(pair) is not list or len(pair) != 2 or not all(type(n) is int and abs(n) < 2**63 for n in pair):
            return None
        a, b = pair
        if not (a != b):
            return None
    return value


def acyclic():
    def check(value, _data):
        item = _parse(value)
        if item is None:
            return False
        from graphlib import TopologicalSorter, CycleError
        sorter = TopologicalSorter()
        for parent, child in item:
            sorter.add(child, parent)
        try:
            sorter.prepare()
        except CycleError:
            return False
        return True

    return Rule(check, "Invalid acyclic.")


def reachable_from(root):
    def check(value, _data):
        item = _parse(value)
        if item is None:
            return False
        seen = {root}
        edges = {}
        for a, b in item:
            edges.setdefault(a, []).append(b)
        stack = [root]
        while stack:
            for node in edges.get(stack.pop(), []):
                if node not in seen:
                    seen.add(node)
                    stack.append(node)
        return all(a in seen for a, _ in item)

    return Rule(check, "Invalid reachable from.")


def bounded_fanout(maximum):
    def check(value, _data):
        item = _parse(value)
        if item is None:
            return False
        edges = {}
        for a, b in item:
            edges.setdefault(a, set()).add(b)
        return all(len(v) <= maximum for v in edges.values())

    return Rule(check, "Invalid bounded fanout.")


def single_parent():
    def check(value, _data):
        item = _parse(value)
        if item is None:
            return False
        return len({b for _, b in item}) == len(item)

    return Rule(check, "Invalid single parent.")


def closed_inventory(expected):
    nodes = frozenset(expected)

    def check(value, _data):
        item = _parse(value)
        if item is None:
            return False
        return {n for pair in item for n in pair} == nodes

    return Rule(check, "Invalid closed inventory.")
