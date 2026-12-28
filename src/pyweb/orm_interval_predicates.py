"""Filter half-open validity periods with nullable expiry. Operations return a new scoped Query and never execute it."""

from sqlalchemy import and_, or_
from .orm_tools import column

def _bounds(query, start, end):
    a, b = column(query.model, start), column(query.model, end)
    return a, b, and_(a.is_not(None), or_(b.is_(None), a < b))



def active_at(query, start, end, instant):
    a, b, valid = _bounds(query, start, end)
    return query.filter(valid, a <= instant, or_(b.is_(None), b > instant))


def covers(query, start, end, low, high):
    if low >= high:
        raise ValueError("Empty interval")
    a, b, valid = _bounds(query, start, end)
    return query.filter(valid, a <= low, or_(b.is_(None), b >= high))


def contained(query, start, end, low, high):
    if low >= high:
        raise ValueError("Empty interval")
    a, b, valid = _bounds(query, start, end)
    return query.filter(valid, a >= low, b <= high)


def adjacent(query, start, end, low, high):
    if low >= high:
        raise ValueError("Empty interval")
    a, b, valid = _bounds(query, start, end)
    return query.filter(valid, or_(b == low, a == high))


def invalid_period(query, start, end):
    a, b, _ = _bounds(query, start, end)
    return query.filter(or_(a.is_(None), and_(b.is_not(None), b <= a)))
