"""Build per-entity transition counts, normalize probabilities, detect forbidden edges, locate repeats and extract final states. Row positions are zero-based in caller-supplied query order."""

from .orm_query_projection_records import project


def state_transitions(query, left, right, *, max_rows=1000, allowed=None):
    """Build per-entity transition counts, normalize probabilities, detect forbidden edges, locate repeats and extract final states. Pass a deterministic order for sequence operations."""
    rows = project(query, left, right, max_rows=max_rows)
    pairs = [(row[left], row[right]) for row in rows]
    from collections import Counter
    states, repeated, violations = {}, [], []
    counts, outgoing = Counter(), Counter()
    for i, (entity, state) in enumerate(pairs):
        if entity in states:
            previous = states[entity]
            edge = (previous, state)
            counts[edge] += 1
            outgoing[previous] += 1
            if previous == state:
                repeated.append(i)
            if allowed is not None and edge not in allowed:
                violations.append((i, edge))
        states[entity] = state
    return dict(counts=dict(counts), final=states, repeated=repeated, violations=violations,
                probabilities={edge: n / outgoing[edge[0]] for edge, n in counts.items()})
