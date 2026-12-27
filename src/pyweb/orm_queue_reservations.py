"""Select runnable jobs, stalled reservations, delayed releases, clock inconsistencies and upcoming work by availability and reservation timestamps. Operations return a new scoped Query and never execute it."""

from sqlalchemy import and_, or_
from .orm_tools import column




def runnable(query, left, right, now, timeout):
    a, b = column(query.model, left), column(query.model, right)
    if timeout <= 0:
        raise ValueError("Expected positive timeout")
    return query.filter(a <= now, or_(b.is_(None), and_(b >= a, b <= now - timeout)))


def stalled(query, left, right, now, timeout):
    a, b = column(query.model, left), column(query.model, right)
    return query.filter(a <= b, b <= now - timeout)


def delayed(query, left, right, now):
    a, b = column(query.model, left), column(query.model, right)
    return query.filter(a > now, b.is_(None))


def clock_errors(query, left, right, now):
    a, b = column(query.model, left), column(query.model, right)
    return query.filter(or_(b < a, b > now, a.is_(None)))


def upcoming(query, left, right, now, horizon, timeout):
    a, b = column(query.model, left), column(query.model, right)
    if horizon <= 0 or timeout <= 0:
        raise ValueError("Invalid horizon or timeout")
    return query.filter(or_(and_(b.is_(None), a > now, a <= now + horizon),
                            and_(a <= b, b <= now, b + timeout > now, b + timeout <= now + horizon)))
