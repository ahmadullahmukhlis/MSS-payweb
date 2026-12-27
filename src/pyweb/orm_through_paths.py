"""Resolve two-hop self relations, retain intermediate provenance, deduplicate targets, suppress return paths and cap expansion. Row positions are zero-based in caller-supplied query order."""

from .orm_query_projection_records import project


def through_paths(query, left, right, *, max_rows=1000, max_paths=10000, include_self=False):
    """Resolve two-hop self relations, retain intermediate provenance, deduplicate targets, suppress return paths and cap expansion. Pass a deterministic order for sequence operations."""
    rows = project(query, left, right, max_rows=max_rows)
    pairs = [(row[left], row[right]) for row in rows]
    from collections import defaultdict
    if type(max_paths) is not int or max_paths <= 0 or type(include_self) is not bool:
        raise ValueError("Invalid traversal policy")
    edges = defaultdict(set)
    for owner, target in pairs:
        if owner is not None and target is not None:
            edges[owner].add(target)
    paths, targets, returns = defaultdict(set), defaultdict(set), set()
    count = 0
    for owner, links in edges.items():
        for middle in links:
            for target in edges.get(middle, ()):
                count += 1
                if count > max_paths:
                    raise ValueError("Expansion exceeds limit")
                if target == owner:
                    returns.add((owner, middle))
                    if not include_self:
                        continue
                paths[owner, target].add(middle)
                targets[owner].add(target)
    return dict(via=dict(paths), targets=dict(targets), returns=returns,
                unresolved=set(edges).difference(targets))
