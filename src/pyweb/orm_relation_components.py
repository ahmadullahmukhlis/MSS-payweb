"""Group disconnected self relations, map membership, isolate self links, detect reciprocal relations and identify redundant undirected links. Row positions are zero-based in caller-supplied query order."""

from .orm_query_projection_records import project


def relation_components(query, left, right, *, max_rows=1000):
    """Group disconnected self relations, map membership, isolate self links, detect reciprocal relations and identify redundant undirected links. Pass a deterministic order for sequence operations."""
    rows = project(query, left, right, max_rows=max_rows)
    pairs = [(row[left], row[right]) for row in rows]
    parent, sizes, redundant, seen = {}, {}, [], set()
    def root(key):
        while parent[key] != key:
            parent[key] = parent[parent[key]]
            key = parent[key]
        return key
    for a, b in pairs:
        if a is None or b is None:
            raise ValueError("Null endpoint")
        for key in (a, b):
            parent.setdefault(key, key)
            sizes.setdefault(key, 1)
        seen.add((a, b))
        x, y = root(a), root(b)
        if x == y:
            redundant.append((a, b))
            continue
        if sizes[x] < sizes[y]:
            x, y = y, x
        parent[y] = x
        sizes[x] += sizes[y]
    members = {key: root(key) for key in parent}
    groups = {}
    for key, leader in members.items():
        groups.setdefault(leader, set()).add(key)
    return dict(groups=groups, membership=members, redundant=redundant,
                loops={a for a, b in seen if a == b},
                mutual={frozenset((a, b)) for a, b in seen if a != b and (b, a) in seen})
