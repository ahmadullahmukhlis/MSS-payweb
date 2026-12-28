"""Separate event delivery backlog from invalid payload records.

Pass a scoped OutboxEvent.query(session) to report. Counts can overlap.
Use predicates to compose filters before pagination. No row contents are returned.
"""

from sqlalchemy import and_, or_, func
from .event_outbox_dispatch import OutboxEvent
from .orm_query_conditional_aggregate import conditional_counts


def predicates(*, now, watermark=1000, max_chars=65536):
    """Build SQL expressions using a reproducible Unix clock in seconds."""
    if type(now) is not int or not 0 <= now <= 253402300799:
        raise ValueError("Invalid report clock")
    if type(watermark) is not int or not 0 <= watermark <= 2147483647:
        raise ValueError("Invalid watermark")
    if type(max_chars) is not int or not 0 <= max_chars <= 2147483647:
        raise ValueError("Invalid max_chars")
    return {
        "pending_before_watermark": and_(OutboxEvent.delivered == 0, OutboxEvent.id <= watermark),
        "oversize_pending": and_(OutboxEvent.delivered == 0, func.length(OutboxEvent.payload) > max_chars),
        "empty_envelope": or_(func.trim(OutboxEvent.name) == "", func.trim(OutboxEvent.payload) == ""),
        "unknown_delivery_flag": OutboxEvent.delivered.not_in((0, 1)),
        "retained_after_watermark": and_(OutboxEvent.delivered == 1, OutboxEvent.id > watermark),
    }


def report(query, *, now, **options):
    """Count matching rows and the scoped population in one SQL statement."""
    if query.model is not OutboxEvent:
        raise TypeError("Expected a OutboxEvent query")
    return conditional_counts(query, predicates(now=now, **options), include_total=True)
