"""Audit Redis dispatch receipts and pending retry policies.

Pass a scoped RedisOutboxEntry.query(session) to report. Counts can overlap.
Use predicates to compose filters before pagination. No row contents are returned.
"""

from sqlalchemy import and_, or_, func
from .redis_queue_outbox import RedisOutboxEntry
from .orm_query_conditional_aggregate import conditional_counts


def predicates(*, now, delay_seconds=3600, char_limit=65536):
    """Build SQL expressions using a reproducible Unix clock in seconds."""
    if type(now) is not int or not 0 <= now <= 253402300799:
        raise ValueError("Invalid report clock")
    if type(delay_seconds) is not int or not 0 <= delay_seconds <= 2147483647:
        raise ValueError("Invalid delay_seconds")
    if type(char_limit) is not int or not 0 <= char_limit <= 2147483647:
        raise ValueError("Invalid char_limit")
    return {
        "missing_receipt": and_(RedisOutboxEntry.delivered.is_(True), or_(RedisOutboxEntry.job_id.is_(None), RedisOutboxEntry.job_id == "")),
        "unconfirmed_receipt": and_(RedisOutboxEntry.delivered.is_(False), RedisOutboxEntry.job_id.is_not(None)),
        "delayed_backlog": and_(RedisOutboxEntry.delivered.is_(False), RedisOutboxEntry.delay >= delay_seconds),
        "invalid_attempt_policy": or_(RedisOutboxEntry.max_attempts < 1, RedisOutboxEntry.delay < 0, RedisOutboxEntry.delay > 31536000),
        "oversized_pending": and_(RedisOutboxEntry.delivered.is_(False), func.length(RedisOutboxEntry.payload) > char_limit),
    }


def report(query, *, now, **options):
    """Count matching rows and the scoped population in one SQL statement."""
    if query.model is not RedisOutboxEntry:
        raise TypeError("Expected a RedisOutboxEntry query")
    return conditional_counts(query, predicates(now=now, **options), include_total=True)
