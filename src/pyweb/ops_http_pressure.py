"""Classify latency and query pressure by request outcome.

Pass a scoped RequestEntry.query(session) to report. Counts can overlap.
Use predicates to compose filters before pagination. No row contents are returned.
"""

from sqlalchemy import and_
from .request_diagnostics import RequestEntry
from .orm_query_conditional_aggregate import conditional_counts


def predicates(*, now, slow_ms=1000, query_limit=50, window=300):
    """Build SQL expressions using a reproducible Unix clock in seconds."""
    if type(now) is not int or not 0 <= now <= 253402300799:
        raise ValueError("Invalid report clock")
    if type(slow_ms) is not int or not 0 <= slow_ms <= 2147483647:
        raise ValueError("Invalid slow_ms")
    if type(query_limit) is not int or not 0 <= query_limit <= 2147483647:
        raise ValueError("Invalid query_limit")
    if type(window) is not int or not 0 <= window <= 2147483647:
        raise ValueError("Invalid window")
    return {
        "slow_success": and_(RequestEntry.status.between(200, 299), RequestEntry.duration_ms >= slow_ms, RequestEntry.incomplete.is_(False)),
        "query_heavy_read": and_(RequestEntry.method.in_(("GET", "HEAD")), RequestEntry.queries >= query_limit),
        "truncated_success": and_(RequestEntry.status.between(200, 299), RequestEntry.incomplete.is_(True)),
        "recent_server_error": and_(RequestEntry.status.between(500, 599), RequestEntry.recorded.between(now - window, now)),
        "recent_throttle": and_(RequestEntry.status == 429, RequestEntry.recorded.between(now - window, now)),
    }


def report(query, *, now, **options):
    """Count matching rows and the scoped population in one SQL statement."""
    if query.model is not RequestEntry:
        raise TypeError("Expected a RequestEntry query")
    return conditional_counts(query, predicates(now=now, **options), include_total=True)
