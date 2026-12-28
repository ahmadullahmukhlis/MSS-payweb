"""Measure recent retry pressure and failed execution latency.

Pass a scoped QueueAttempt.query(session) to report. Counts can overlap.
Use predicates to compose filters before pagination. No row contents are returned.
"""

from sqlalchemy import and_, or_
from .queue_history import QueueAttempt
from .orm_query_conditional_aggregate import conditional_counts


def predicates(*, now, minutes=60, slow_ms=10000):
    """Build SQL expressions using a reproducible Unix clock in seconds."""
    if type(now) is not int or not 0 <= now <= 253402300799:
        raise ValueError("Invalid report clock")
    if type(minutes) is not int or not 0 <= minutes <= 2147483647:
        raise ValueError("Invalid minutes")
    if type(slow_ms) is not int or not 0 <= slow_ms <= 2147483647:
        raise ValueError("Invalid slow_ms")
    return {
        "slow_failure": and_(QueueAttempt.outcome == "failed", QueueAttempt.runtime_ms >= slow_ms, QueueAttempt.minute.between(now // 60 - minutes + 1, now // 60)),
        "recent_retries": and_(QueueAttempt.outcome == "retried", QueueAttempt.minute.between(now // 60 - minutes + 1, now // 60)),
        "instant_failures": and_(QueueAttempt.outcome == "failed", QueueAttempt.runtime_ms == 0),
        "slow_completions": and_(QueueAttempt.outcome == "done", QueueAttempt.runtime_ms >= slow_ms),
        "invalid_history": or_(QueueAttempt.minute > now // 60, QueueAttempt.runtime_ms < 0, QueueAttempt.outcome.not_in(("done", "retried", "failed"))),
    }


def report(query, *, now, **options):
    """Count matching rows and the scoped population in one SQL statement."""
    if query.model is not QueueAttempt:
        raise TypeError("Expected a QueueAttempt query")
    return conditional_counts(query, predicates(now=now, **options), include_total=True)
