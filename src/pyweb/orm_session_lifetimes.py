"""Query session creation and activity clocks for idle expiry, absolute age, refresh eligibility, invalid chronology and inactivity warnings. Operations return a new scoped Query and never execute it."""

from sqlalchemy import or_, func
from .orm_tools import column




def idle(query, left, right, now, timeout):
    a, b = column(query.model, left), column(query.model, right)
    return query.filter(a <= now, func.coalesce(b, a) >= a, func.coalesce(b, a) <= now - timeout)


def absolute_expiry(query, left, right, now, lifespan):
    a, b = column(query.model, left), column(query.model, right)
    return query.filter(a <= now - lifespan, or_(b.is_(None), b.between(a, now)))


def renewable(query, left, right, now, idle_limit, lifetime):
    a, b = column(query.model, left), column(query.model, right)
    if min(idle_limit, lifetime) <= 0:
        raise ValueError("Invalid session limits")
    last = func.coalesce(b, a)
    return query.filter(a > now - lifetime, last.between(a, now), last > now - idle_limit)


def chronology_error(query, left, right, now):
    a, b = column(query.model, left), column(query.model, right)
    return query.filter(or_(a.is_(None), a > now, b < a, b > now))


def idle_warning(query, left, right, now, timeout, warning):
    a, b = column(query.model, left), column(query.model, right)
    if not 0 < warning < timeout:
        raise ValueError("Invalid warning window")
    last = func.coalesce(b, a)
    return query.filter(last >= a, last > now - timeout, last <= now - timeout + warning)
