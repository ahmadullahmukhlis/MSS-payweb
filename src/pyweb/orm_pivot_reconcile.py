"""Validate a desired pivot inventory, plan insertions and removals, preserve out-of-scope links, flag duplicate rows and guard destructive changes. Row positions are zero-based in caller-supplied query order."""

from .orm_query_projection_records import project


def pivot_reconcile(query, left, right, *, max_rows=1000, desired=None, max_removals=0):
    """Validate a desired pivot inventory, plan insertions and removals, preserve out-of-scope links, flag duplicate rows and guard destructive changes. Pass a deterministic order for sequence operations."""
    rows = project(query, left, right, max_rows=max_rows)
    pairs = [(row[left], row[right]) for row in rows]
    from collections import Counter
    from itertools import islice
    if type(max_removals) is not int or max_removals < 0:
        raise ValueError("Invalid removal limit")
    counts = Counter(pairs)
    if desired is None:
        desired = {}
    if not isinstance(desired, dict) or len(desired) > max_rows:
        raise ValueError("Invalid inventory")
    wanted = set()
    for owner, targets in desired.items():
        if owner is None or isinstance(targets, (str, bytes)):
            raise ValueError("Invalid assignment")
        for target in islice(targets, max_rows + 1):
            if target is None or (owner, target) in wanted or len(wanted) >= max_rows:
                raise ValueError("Invalid target")
            wanted.add((owner, target))
    managed = {pair for pair in counts if pair[0] in desired}
    from .orm_pivot_difference import pivot_difference
    plan = pivot_difference(managed, wanted)
    remove = plan['detach']
    if sum(counts[pair] for pair in remove) > max_removals:
        raise ValueError("Removal budget exceeded")
    return dict(**plan,
                untouched=set(counts) - managed, duplicates={p: n for p, n in counts.items() if n > 1})
