"""Separate stale workers from delayed pause acknowledgements.

Pass a scoped Worker.query(session) to report. Counts can overlap.
Use predicates to compose filters before pagination. No row contents are returned.
"""

from sqlalchemy import and_, or_
from .queue_supervision import Worker
from .orm_query_conditional_aggregate import conditional_counts


def predicates(*, now, lag=60):
    """Build SQL expressions using a reproducible Unix clock in seconds."""
    if type(now) is not int or not 0 <= now <= 253402300799:
        raise ValueError("Invalid report clock")
    if type(lag) is not int or not 0 <= lag <= 2147483647:
        raise ValueError("Invalid lag")
    return {
        "lost_busy": and_(Worker.state == "busy", Worker.expires <= now),
        "lost_idle": and_(Worker.state == "idle", Worker.expires <= now),
        "pause_pending": and_(Worker.paused.is_(True), Worker.state.in_(("busy", "idle")), Worker.expires > now),
        "heartbeat_lag": and_(Worker.state != "stopped", Worker.seen < now - lag, Worker.expires > now),
        "invalid_clock": or_(Worker.seen < Worker.started, Worker.seen > now, Worker.expires < Worker.seen),
    }


def report(query, *, now, **options):
    """Count matching rows and the scoped population in one SQL statement."""
    if query.model is not Worker:
        raise TypeError("Expected a Worker query")
    return conditional_counts(query, predicates(now=now, **options), include_total=True)
