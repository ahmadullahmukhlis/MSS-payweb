"""Select workers by active job count and concurrency limits for assignment, draining, overload, packing and saturation. Operations return a new scoped Query and never execute it."""

from .orm_tools import column




def assignable(query, left, right, jobs):
    a, b = column(query.model, left), column(query.model, right)
    if type(jobs) is not int or jobs < 1:
        raise ValueError("Invalid batch")
    return query.filter(a >= 0, b - a >= jobs)


def draining(query, left, right):
    a, b = column(query.model, left), column(query.model, right)
    return query.filter(a > 0, b == 0)


def overloaded(query, left, right):
    a, b = column(query.model, left), column(query.model, right)
    return query.filter(b > 0, a > b)


def best_fit(query, left, right, jobs):
    a, b = column(query.model, left), column(query.model, right)
    if type(jobs) is not int or jobs < 1:
        raise ValueError("Invalid batch")
    return query._new(
        query.statement.where(a >= 0, b - a >= jobs).order_by(None).order_by(b - a, b))


def saturated(query, left, right, fraction):
    a, b = column(query.model, left), column(query.model, right)
    if not 0 < fraction <= 1:
        raise ValueError("Invalid fraction")
    return query.filter(b > 0, a <= b, a >= b * fraction)
