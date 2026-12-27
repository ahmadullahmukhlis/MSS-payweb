"""Query notification delivery and receipt clocks for pending reads, late reads, timely engagement, invalid receipts and retention cleanup. Operations return a new scoped Query and never execute it."""

from sqlalchemy import or_
from .orm_tools import column




def pending(query, left, right, now, grace):
    a, b = column(query.model, left), column(query.model, right)
    return query.filter(a <= now - grace, b.is_(None))


def late(query, left, right, now, sla):
    a, b = column(query.model, left), column(query.model, right)
    return query.filter(b.between(a, now), b - a > sla)


def timely(query, left, right, now, sla):
    a, b = column(query.model, left), column(query.model, right)
    return query.filter(b.between(a, now), b - a <= sla)


def bad_receipt(query, left, right, now):
    a, b = column(query.model, left), column(query.model, right)
    return query.filter(b.is_not(None), or_(a.is_(None), b < a, b > now))


def prunable(query, left, right, now, delivered_age, read_age):
    a, b = column(query.model, left), column(query.model, right)
    if min(delivered_age, read_age) < 0:
        raise ValueError("Negative retention")
    return query.filter(a <= now - delivered_age, b >= a, b <= now - read_age)
