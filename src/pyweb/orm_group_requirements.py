"""Select groups by required values, forbidden combinations, exact inventories, missing options and exclusive choice. Operations return a new scoped Query and never execute it."""

from sqlalchemy import and_, func
from .orm_tools import column

from sqlalchemy import select, case


def _hits(v, values):
    if not isinstance(values, (tuple, list)) or not 1 <= len(values) <= 100:
        raise ValueError("Invalid inventory")
    if None in values or len(set(values)) != len(values):
        raise ValueError("Expected distinct non-null values")
    return func.count(func.distinct(case((v.in_(values), v))))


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



def includes_all(query, left, right, values):
    a, b = column(query.model, left), column(query.model, right)
    g, v = _scope(query, a, b)
    return _filter(query, a, g, _hits(v, values) == len(values))


def excludes_all(query, left, right, values):
    a, b = column(query.model, left), column(query.model, right)
    g, v = _scope(query, a, b)
    return _filter(query, a, g, _hits(v, values) == 0)


def exact_inventory(query, left, right, values):
    a, b = column(query.model, left), column(query.model, right)
    g, v = _scope(query, a, b)
    return _filter(query, a, g, and_(_hits(v, values) == len(values), func.count(func.distinct(v)) == len(values), func.count(v) == func.count()))


def missing_any(query, left, right, values):
    a, b = column(query.model, left), column(query.model, right)
    g, v = _scope(query, a, b)
    return _filter(query, a, g, _hits(v, values) < len(values))


def exactly_one(query, left, right, values):
    a, b = column(query.model, left), column(query.model, right)
    g, v = _scope(query, a, b)
    return _filter(query, a, g, _hits(v, values) == 1)
