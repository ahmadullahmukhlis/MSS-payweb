"""Merge half-open ranges, find gaps, detect overlaps, measure coverage and locate peak concurrency. Row positions are zero-based in caller-supplied query order."""

from .orm_query_projection_records import project


def interval_coverage(query, left, right, *, max_rows=1000):
    """Merge half-open ranges, find gaps, detect overlaps, measure coverage and locate peak concurrency. Pass a deterministic order for sequence operations."""
    rows = project(query, left, right, max_rows=max_rows)
    pairs = [(row[left], row[right]) for row in rows]
    from collections import Counter
    events = Counter()
    for start, end in pairs:
        if start is None or end is None or start >= end:
            raise ValueError("Expected increasing endpoints")
        events[start] += 1
        events[end] -= 1
    merged, gaps, overlaps, peaks = [], [], [], []
    active = peak = total = 0
    points = sorted(events)
    for start, end in zip(points, points[1:]):
        active += events[start]
        if not active:
            gaps.append((start, end))
            continue
        total += end - start
        if merged and merged[-1][1] == start:
            merged[-1] = merged[-1][0], end
        else:
            merged.append((start, end))
        if active > 1:
            overlaps.append((start, end, active))
        if active > peak:
            peak, peaks = active, []
        if active == peak:
            peaks.append((start, end))
    return dict(merged=merged, gaps=gaps, overlaps=overlaps, covered=total, peak=peak, peaks=peaks)
