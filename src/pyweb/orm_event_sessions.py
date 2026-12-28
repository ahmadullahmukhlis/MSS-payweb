"""Sessionize per actor by inactivity, retain row membership, identify repeat visits, report idle intervals and isolate singletons. Row positions are zero-based in caller-supplied query order."""

from .orm_query_projection_records import project


def event_sessions(query, left, right, *, max_rows=1000, timeout=2):
    """Sessionize per actor by inactivity, retain row membership, identify repeat visits, report idle intervals and isolate singletons. Pass a deterministic order for sequence operations."""
    rows = project(query, left, right, max_rows=max_rows)
    pairs = [(row[left], row[right]) for row in rows]
    if timeout <= 0:
        raise ValueError("Invalid timeout")
    sessions, idle, membership = {}, [], {}
    for i, (actor, time) in enumerate(pairs):
        visits = sessions.setdefault(actor, [])
        if visits:
            last = visits[-1][-1]
            if time < last:
                raise ValueError("Unordered actor history")
            if time - last > timeout:
                idle.append((actor, last, time))
                visits.append([])
        else:
            visits.append([])
        visits[-1].append(time)
        membership[i] = (actor, len(visits) - 1)
    return dict(sessions=sessions, idle=idle, membership=membership,
                repeat={k for k, v in sessions.items() if len(v) > 1},
                singletons=[(a, i) for a, visits in sessions.items()
                            for i, visit in enumerate(visits) if len(visit) == 1])
