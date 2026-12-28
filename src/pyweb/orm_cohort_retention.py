"""Assign acquisition cohorts, deduplicate activity, calculate relative retention, detect reactivation and censor incomplete periods. Row positions are zero-based in caller-supplied query order."""

from .orm_query_projection_records import project


def cohort_retention(query, left, right, *, max_rows=1000, through=None):
    """Assign acquisition cohorts, deduplicate activity, calculate relative retention, detect reactivation and censor incomplete periods. Pass a deterministic order for sequence operations."""
    rows = project(query, left, right, max_rows=max_rows)
    pairs = [(row[left], row[right]) for row in rows]
    from collections import Counter
    activity = {}
    for actor, period in pairs:
        if type(period) is not int:
            raise ValueError("Integer periods required")
        if through is None or period <= through:
            activity.setdefault(actor, set()).add(period)
    if through is None:
        through = max((max(v) for v in activity.values()), default=0)
    cohorts = {k: min(v) for k, v in activity.items()}
    sizes = Counter(cohorts.values())
    active, revived = Counter(), []
    for actor, periods in activity.items():
        first = cohorts[actor]
        for period in sorted(periods):
            active[first, period - first] += 1
            if period > first and period - 1 not in periods:
                revived.append((actor, period))
    return dict(cohorts=cohorts, sizes=dict(sizes), active=dict(active), revived=revived,
                retention={k: n / sizes[k[0]] for k, n in active.items()},
                last_observed_age={c: through - c for c in sizes})
