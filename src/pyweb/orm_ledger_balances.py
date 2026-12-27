"""Select integer debit and credit rows by posting invariants and net movement. Operations return a new scoped Query and never execute it."""

from sqlalchemy import and_, or_, func
from .orm_tools import column




def valid_posting(query, left, right):
    a, b = column(query.model, left), column(query.model, right)
    return query.filter(or_(and_(a > 0, b == 0), and_(b > 0, a == 0)))


def malformed(query, left, right):
    a, b = column(query.model, left), column(query.model, right)
    return query.filter(or_(a.is_(None), b.is_(None), a < 0, b < 0, and_(a > 0, b > 0), and_(a == 0, b == 0)))


def net_band(query, left, right, low, high):
    a, b = column(query.model, left), column(query.model, right)
    return query.filter((a - b).between(low, high))


def gross_over(query, left, right, limit):
    a, b = column(query.model, left), column(query.model, right)
    return query.filter(func.abs(a) + func.abs(b) > limit)


def unbalanced(query, left, right, tolerance):
    a, b = column(query.model, left), column(query.model, right)
    if tolerance < 0:
        raise ValueError("Invalid tolerance")
    return query.filter(func.abs(a - b) > tolerance)
