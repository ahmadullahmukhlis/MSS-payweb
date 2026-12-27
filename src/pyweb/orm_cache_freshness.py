"""Query soft and hard cache expiry for stale reads, mandatory refresh, invalid windows, proactive warming and permanent entries. Operations return a new scoped Query and never execute it."""

from sqlalchemy import and_, or_
from .orm_tools import column




def stale_readable(query, left, right, now):
    a, b = column(query.model, left), column(query.model, right)
    return query.filter(a <= now, b > now)


def must_refresh(query, left, right, now):
    a, b = column(query.model, left), column(query.model, right)
    return query.filter(b <= now, or_(a.is_(None), a <= b))


def invalid_window(query, left, right):
    a, b = column(query.model, left), column(query.model, right)
    return query.filter(or_(a > b, and_(a.is_not(None), b.is_(None))))


def warm_ahead(query, left, right, now, horizon):
    a, b = column(query.model, left), column(query.model, right)
    if horizon <= 0:
        raise ValueError("Invalid horizon")
    return query.filter(a > now, a <= now + horizon, b >= a)


def permanent(query, left, right):
    a, b = column(query.model, left), column(query.model, right)
    return query.filter(a.is_(None), b.is_(None))
