"""Filter groups by observed span, mean band, population variance, extreme skew and concentration. Operations return a new scoped Query and never execute it."""

from sqlalchemy import and_, func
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



def span(query, left, right, minimum):
    a, b = column(query.model, left), column(query.model, right)
    g, v = _scope(query, a, b)
    return _filter(query, a, g, func.max(v) - func.min(v) >= minimum)


def mean_band(query, left, right, low, high):
    a, b = column(query.model, left), column(query.model, right)
    g, v = _scope(query, a, b)
    return _filter(query, a, g, func.avg(v).between(low, high))


def variance_above(query, left, right, threshold):
    a, b = column(query.model, left), column(query.model, right)
    g, v = _scope(query, a, b)
    if threshold < 0:
        raise ValueError("Negative variance")
    mean = func.avg(v)
    return _filter(query, a, g, func.avg(1.0 * v * v) - mean * mean > threshold)


def upper_skew(query, left, right):
    a, b = column(query.model, left), column(query.model, right)
    g, v = _scope(query, a, b)
    return _filter(query, a, g, func.max(v) - func.avg(v) > func.avg(v) - func.min(v))


def dominant_max(query, left, right, fraction):
    a, b = column(query.model, left), column(query.model, right)
    g, v = _scope(query, a, b)
    if not 0 <= fraction <= 1:
        raise ValueError("Invalid share")
    return _filter(query, a, g, and_(func.min(v) >= 0, func.sum(v) > 0, func.max(v) > fraction * func.sum(v)))
