"""Separate query failures from slow watchers and model bursts.

Pass a scoped WatcherEntry.query(session) to report. Counts can overlap.
Use predicates to compose filters before pagination. No row contents are returned.
"""

from sqlalchemy import and_
from .watchers import WatcherEntry
from .orm_query_conditional_aggregate import conditional_counts


def predicates(*, now, batch_size=100, window=600, threshold_ms=1500):
    """Build SQL expressions using a reproducible Unix clock in seconds."""
    if type(now) is not int or not 0 <= now <= 253402300799:
        raise ValueError("Invalid report clock")
    if type(batch_size) is not int or not 0 <= batch_size <= 2147483647:
        raise ValueError("Invalid batch_size")
    if type(window) is not int or not 0 <= window <= 2147483647:
        raise ValueError("Invalid window")
    if type(threshold_ms) is not int or not 0 <= threshold_ms <= 2147483647:
        raise ValueError("Invalid threshold_ms")
    return {
        "failed_queries": and_(WatcherEntry.kind == "query", WatcherEntry.outcome == "error"),
        "slow_queries": and_(WatcherEntry.kind == "query", WatcherEntry.slow.is_(True), WatcherEntry.outcome == "ok"),
        "large_model_operations": and_(WatcherEntry.kind == "model", WatcherEntry.count > batch_size),
        "critical_logs": and_(WatcherEntry.kind == "log", WatcherEntry.action == "critical", WatcherEntry.recorded.between(now - window, now)),
        "uncategorized_latency": and_(WatcherEntry.slow.is_(False), WatcherEntry.duration_ms >= threshold_ms),
    }


def report(query, *, now, **options):
    """Count matching rows and the scoped population in one SQL statement."""
    if query.model is not WatcherEntry:
        raise TypeError("Expected a WatcherEntry query")
    return conditional_counts(query, predicates(now=now, **options), include_total=True)
