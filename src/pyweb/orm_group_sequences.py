"""Check integer sequence continuity, repeated positions, missing starts, exact coverage and excessive gaps. Operations return a new scoped Query and never execute it."""

from sqlalchemy import and_, or_, func
from .orm_tools import column

from sqlalchemy import select


def _scope(query, a, b):
    stmt = query._select()
    if stmt._limit_clause is not None or stmt._offset_clause is not None or stmt._fetch_clause is not None:
        raise ValueError("Apply group filters before pagination")
    source = stmt.order_by(None).with_only_columns(
        a.label("bucket"), b.label("metric"), maintain_column_froms=True).subquery()
    return source.c.bucket, source.c.metric


def _filter(query, field, group, predicate):
    # SQL IN deliberately excludes records without a group key.
    keys = select(group).group_by(group).having(predicate)
    return query.filter(field.in_(keys))



def contiguous(query, left, right):
    a, b = column(query.model, left), column(query.model, right)
    g, v = _scope(query, a, b)
    return _filter(query, a, g, func.max(v) - func.min(v) + 1 == func.count(func.distinct(v)))


def repeated(query, left, right):
    a, b = column(query.model, left), column(query.model, right)
    g, v = _scope(query, a, b)
    return _filter(query, a, g, func.count(v) > func.count(func.distinct(v)))


def wrong_origin(query, left, right, origin):
    a, b = column(query.model, left), column(query.model, right)
    g, v = _scope(query, a, b)
    return _filter(query, a, g, or_(func.min(v) != origin, func.count(v) == 0))


def exact_span(query, left, right, low, high):
    a, b = column(query.model, left), column(query.model, right)
    g, v = _scope(query, a, b)
    if low > high:
        raise ValueError("Reversed span")
    return _filter(query, a, g, and_(func.min(v) == low, func.max(v) == high, func.count(func.distinct(v)) == high - low + 1))


def missing_over(query, left, right, budget):
    a, b = column(query.model, left), column(query.model, right)
    g, v = _scope(query, a, b)
    return _filter(query, a, g, func.max(v) - func.min(v) + 1 - func.count(func.distinct(v)) > budget)
