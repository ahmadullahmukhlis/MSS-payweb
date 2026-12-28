"""Detect schedule overruns and inconsistent terminal history.

Pass a scoped ScheduleExecution.query(session) to report. Counts can overlap.
Use predicates to compose filters before pagination. No row contents are returned.
"""

from sqlalchemy import and_, or_
from .scheduler_execution_history import ScheduleExecution
from .orm_query_conditional_aggregate import conditional_counts


def predicates(*, now, timeout=3600, window=900):
    """Build SQL expressions using a reproducible Unix clock in seconds."""
    if type(now) is not int or not 0 <= now <= 253402300799:
        raise ValueError("Invalid report clock")
    if type(timeout) is not int or not 0 <= timeout <= 2147483647:
        raise ValueError("Invalid timeout")
    if type(window) is not int or not 0 <= window <= 2147483647:
        raise ValueError("Invalid window")
    return {
        "overrun": and_(ScheduleExecution.state == "running", ScheduleExecution.finished.is_(None), ScheduleExecution.started < now - timeout),
        "recent_failure": and_(ScheduleExecution.state == "failed", ScheduleExecution.finished.between(now - window, now)),
        "slow_success": and_(ScheduleExecution.state == "completed", ScheduleExecution.finished - ScheduleExecution.started >= timeout),
        "terminal_without_end": and_(ScheduleExecution.state.in_(("completed", "failed")), ScheduleExecution.finished.is_(None)),
        "inconsistent_clock": or_(ScheduleExecution.finished < ScheduleExecution.started, ScheduleExecution.started > now, ScheduleExecution.finished > now),
    }


def report(query, *, now, **options):
    """Count matching rows and the scoped population in one SQL statement."""
    if query.model is not ScheduleExecution:
        raise TypeError("Expected a ScheduleExecution query")
    return conditional_counts(query, predicates(now=now, **options), include_total=True)
