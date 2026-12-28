"""Audit source and destination columns for pending copies, mismatches, orphan values, default collisions and normalized equivalence. Operations return a new scoped Query and never execute it."""

from sqlalchemy import func
from .orm_tools import column




def pending(query, left, right):
    a, b = column(query.model, left), column(query.model, right)
    return query.filter(a.is_not(None), b.is_(None))


def conflicts(query, left, right):
    a, b = column(query.model, left), column(query.model, right)
    return query.filter(a.is_not(None), b.is_not(None), func.lower(func.trim(a)) != func.lower(func.trim(b)))


def orphaned(query, left, right):
    a, b = column(query.model, left), column(query.model, right)
    return query.filter(a.is_(None), b.is_not(None))


def default_collision(query, left, right, default):
    a, b = column(query.model, left), column(query.model, right)
    return query.filter(b == default, a.is_not(None), a != default)


def normalization_only(query, left, right):
    a, b = column(query.model, left), column(query.model, right)
    return query.filter(a != b, func.lower(func.trim(a)) == func.lower(func.trim(b)))
