"""Compare original and replicated integer revisions for bootstrap, lag, rollback, invalid counters and accepted drift. Operations return a new scoped Query and never execute it."""

from sqlalchemy import or_
from .orm_tools import column




def bootstrap(query, left, right):
    a, b = column(query.model, left), column(query.model, right)
    return query.filter(a >= 0, b.is_(None))


def behind(query, left, right, threshold):
    a, b = column(query.model, left), column(query.model, right)
    if type(threshold) is not int or threshold < 1:
        raise ValueError("Invalid lag")
    return query.filter(b >= 0, a - b >= threshold)


def ahead(query, left, right):
    a, b = column(query.model, left), column(query.model, right)
    return query.filter(a >= 0, b > a)


def corrupt(query, left, right):
    a, b = column(query.model, left), column(query.model, right)
    return query.filter(or_(a.is_(None), a < 0, b < 0))


def acceptable(query, left, right, maximum_lag):
    a, b = column(query.model, left), column(query.model, right)
    if type(maximum_lag) is not int or maximum_lag < 0:
        raise ValueError("Invalid lag")
    return query.filter(b >= 0, (a - b).between(0, maximum_lag))
