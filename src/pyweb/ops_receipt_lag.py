"""Find stalled notification handoffs and retention candidates.

Pass a scoped DeliveryReceipt.query(session) to report. Counts can overlap.
Use predicates to compose filters before pagination. No row contents are returned.
"""

from sqlalchemy import and_, or_
from .durable_notification_receipts import DeliveryReceipt
from .orm_query_conditional_aggregate import conditional_counts


def predicates(*, now, grace=300, confirmation=3600, retention=86400):
    """Build SQL expressions using a reproducible Unix clock in seconds."""
    if type(now) is not int or not 0 <= now <= 253402300799:
        raise ValueError("Invalid report clock")
    if type(grace) is not int or not 0 <= grace <= 2147483647:
        raise ValueError("Invalid grace")
    if type(confirmation) is not int or not 0 <= confirmation <= 2147483647:
        raise ValueError("Invalid confirmation")
    if type(retention) is not int or not 0 <= retention <= 2147483647:
        raise ValueError("Invalid retention")
    return {
        "not_submitted": and_(DeliveryReceipt.status == "pending", DeliveryReceipt.updated < now - grace),
        "awaiting_confirmation": and_(DeliveryReceipt.status == "accepted", DeliveryReceipt.updated < now - confirmation),
        "recent_failure": and_(DeliveryReceipt.status == "failed", DeliveryReceipt.updated.between(now - grace, now)),
        "expired_success": and_(DeliveryReceipt.status == "delivered", DeliveryReceipt.updated < now - retention),
        "clock_or_state_error": or_(DeliveryReceipt.updated > now, DeliveryReceipt.status.not_in(("delivered", "failed", "pending", "accepted"))),
    }


def report(query, *, now, **options):
    """Count matching rows and the scoped population in one SQL statement."""
    if query.model is not DeliveryReceipt:
        raise TypeError("Expected a DeliveryReceipt query")
    return conditional_counts(query, predicates(now=now, **options), include_total=True)
