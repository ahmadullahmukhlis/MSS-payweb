"""Select complete, empty, sparse, mixed or sufficiently observed groups before pagination. Operations return a new scoped Query and never execute it."""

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



def complete(query, left, right):
    a, b = column(query.model, left), column(query.model, right)
    g, v = _scope(query, a, b)
    return _filter(query, a, g, func.count(v) == func.count())


def empty(query, left, right):
    a, b = column(query.model, left), column(query.model, right)
    g, v = _scope(query, a, b)
    return _filter(query, a, g, func.count(v) == 0)


def sparse(query, left, right, fraction):
    a, b = column(query.model, left), column(query.model, right)
    g, v = _scope(query, a, b)
    if not 0 <= fraction <= 1:
        raise ValueError("Expected coverage ratio")
    return _filter(query, a, g, func.count(v) < func.count() * fraction)


def mixed(query, left, right):
    a, b = column(query.model, left), column(query.model, right)
    g, v = _scope(query, a, b)
    return _filter(query, a, g, and_(func.count(v) > 0, func.count(v) < func.count()))


def observed(query, left, right, minimum):
    a, b = column(query.model, left), column(query.model, right)
    g, v = _scope(query, a, b)
    return _filter(query, a, g, func.count(v) >= minimum)
