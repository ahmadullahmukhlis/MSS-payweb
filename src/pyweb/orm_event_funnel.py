"""Match ordered milestones, attribute dropoffs, identify skipped stages, retain conversion paths and compute conditional conversion. Row positions are zero-based in caller-supplied query order."""

from .orm_query_projection_records import project


def event_funnel(query, left, right, *, max_rows=1000, stages=(1, 2, 3)):
    """Match ordered milestones, attribute dropoffs, identify skipped stages, retain conversion paths and compute conditional conversion. Pass a deterministic order for sequence operations."""
    rows = project(query, left, right, max_rows=max_rows)
    pairs = [(row[left], row[right]) for row in rows]
    if not isinstance(stages, (list, tuple)) or not 1 <= len(stages) <= 100 or len(set(stages)) != len(stages):
        raise ValueError("Expected distinct stages")
    positions = {stage: i for i, stage in enumerate(stages)}
    paths, skipped, dropoffs = {}, [], {}
    counts = [0] * len(stages)
    for i, (actor, event) in enumerate(pairs):
        path = paths.setdefault(actor, [])
        index = positions.get(event, -1)
        if index == len(path):
            path.append(i)
            counts[index] += 1
        elif index > len(path):
            skipped.append(i)
    for actor, path in paths.items():
        if len(path) < len(stages):
            dropoffs[actor] = stages[len(path)]
    prior = [len(paths)] + counts[:-1]
    return dict(paths=paths, skipped=skipped, dropoffs=dropoffs, reached=counts,
                conversion=[n / p if p else None for n, p in zip(counts, prior)])
