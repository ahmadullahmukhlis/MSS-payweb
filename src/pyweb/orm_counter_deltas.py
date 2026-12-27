"""Detect counter resets, calculate elapsed rates, distinguish missing intervals, segment runs and reconstruct cumulative counts. Row positions are zero-based in caller-supplied query order."""

from .orm_query_projection_records import project


def counter_deltas(query, left, right, *, max_rows=1000, expected_step=1):
    """Detect counter resets, calculate elapsed rates, distinguish missing intervals, segment runs and reconstruct cumulative counts. Pass a deterministic order for sequence operations."""
    rows = project(query, left, right, max_rows=max_rows)
    pairs = [(row[left], row[right]) for row in rows]
    if expected_step <= 0:
        raise ValueError("Expected positive interval")
    resets, gaps, rates, cumulative, runs = [], [], [], [], []
    previous = None
    total = 0
    for time, count in pairs:
        if count < 0:
            raise ValueError("Negative counter")
        if previous is None:
            runs.append([time, time, 0])
        else:
            last, value = previous
            elapsed = time - last
            if elapsed <= 0:
                raise ValueError("Time must increase")
            if elapsed > expected_step:
                gaps.append((last, time))
            if count < value:
                resets.append(time)
                runs.append([time, time, 0])
                delta = count
            else:
                delta = count - value
            total += delta
            runs[-1][1] = time
            runs[-1][2] += delta
            rates.append((time, delta / elapsed))
        cumulative.append((time, total))
        previous = time, count
    return dict(resets=resets, gaps=gaps, rates=rates, cumulative=cumulative, runs=runs)
