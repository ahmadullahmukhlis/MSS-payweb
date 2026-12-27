"""Check duplicate links, missing endpoints, owner fanout, inverse exclusivity and one-to-one eligibility. Row positions are zero-based in caller-supplied query order."""

from .orm_query_projection_records import project


def pivot_cardinality(query, left, right, *, max_rows=1000):
    """Check duplicate links, missing endpoints, owner fanout, inverse exclusivity and one-to-one eligibility. Pass a deterministic order for sequence operations."""
    rows = project(query, left, right, max_rows=max_rows)
    pairs = [(row[left], row[right]) for row in rows]
    from collections import Counter, defaultdict
    owners, targets = defaultdict(set), defaultdict(set)
    missing = []
    for index, (owner, target) in enumerate(pairs):
        if owner is None or target is None:
            missing.append(index)
            continue
        owners[owner].add(target)
        targets[target].add(owner)
    duplicates = {pair: n for pair, n in Counter(pairs).items() if n > 1}
    fanout = {k: v for k, v in owners.items() if len(v) > 1}
    shared = {k: v for k, v in targets.items() if len(v) > 1}
    unique = {k: next(iter(v)) for k, v in owners.items()
              if k not in fanout and v.isdisjoint(shared) and (k, next(iter(v))) not in duplicates}
    return dict(duplicates=duplicates, missing=missing, fanout=fanout, shared=shared, unique=unique)
