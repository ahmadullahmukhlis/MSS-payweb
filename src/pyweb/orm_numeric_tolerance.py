"""Filter paired measurements by absolute error, relative error, ratio band, direction and sign reversal. Operations return a new scoped Query and never execute it."""

from sqlalchemy import and_, or_, func
from .orm_tools import column

from math import isfinite


def _numbers(query, left, right, *bounds):
    if any(type(x) not in (int, float) or not isfinite(x) for x in bounds):
        raise ValueError("Expected finite bounds")
    return column(query.model, left), column(query.model, right)



def within_error(query, actual, reference, tolerance):
    a, b = _numbers(query, actual, reference, tolerance)
    if tolerance < 0:
        raise ValueError("Negative tolerance")
    return query.filter(func.abs(a - b) <= tolerance)


def relative_error(query, actual, reference, fraction):
    a, b = _numbers(query, actual, reference, fraction)
    if fraction < 0:
        raise ValueError("Negative fraction")
    return query.filter(func.abs(a - b) <= fraction * func.abs(b))


def ratio_band(query, actual, reference, low, high):
    a, b = _numbers(query, actual, reference, low, high)
    if low > high:
        raise ValueError("Reversed ratio band")
    return query.filter((a / func.nullif(b, 0)).between(low, high))


def signed_deviation(query, actual, reference, low, high):
    a, b = _numbers(query, actual, reference, low, high)
    if low > high:
        raise ValueError("Reversed deviation band")
    return query.filter((a - b).between(low, high))


def opposite_signs(query, actual, reference):
    a, b = _numbers(query, actual, reference)
    return query.filter(or_(and_(a < 0, b > 0), and_(a > 0, b < 0)))
