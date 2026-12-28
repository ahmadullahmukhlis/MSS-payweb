"""Identify stalled and inconsistent queue reservations.

Pass a scoped Job.query(session) to report. Counts can overlap.
Use predicates to compose filters before pagination. No row contents are returned.
"""

from sqlalchemy import and_, or_
from .queue import Job
from .orm_query_conditional_aggregate import conditional_counts


def predicates(*, now, grace=300, attempt_limit=3):
    """Build SQL expressions using a reproducible Unix clock in seconds."""
    if type(now) is not int or not 0 <= now <= 253402300799:
        raise ValueError("Invalid report clock")
    if type(grace) is not int or not 0 <= grace <= 2147483647:
        raise ValueError("Invalid grace")
    if type(attempt_limit) is not int or not 0 <= attempt_limit <= 2147483647:
        raise ValueError("Invalid attempt_limit")
    return {
        "overdue_retry": and_(Job.state == "pending", Job.attempts > 0, Job.available <= now - grace),
        "expired_running": and_(Job.state == "running", Job.lease_until <= now),
        "missing_lease": and_(Job.state == "running", or_(Job.lease_until.is_(None), Job.lease_token.is_(None))),
        "orphan_step": and_(Job.chain_step.is_not(None), Job.group_id.is_(None)),
        "exhausted_pending": and_(Job.state == "pending", Job.attempts >= attempt_limit),
    }


def report(query, *, now, **options):
    """Count matching rows and the scoped population in one SQL statement."""
    if query.model is not Job:
        raise TypeError("Expected a Job query")
    return conditional_counts(query, predicates(now=now, **options), include_total=True)
