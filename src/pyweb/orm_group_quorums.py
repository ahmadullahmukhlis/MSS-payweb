"""Evaluate voting groups by majority, unanimity, tied votes, turnout and veto rules. Operations return a new scoped Query and never execute it."""

from sqlalchemy import and_, func
from .orm_tools import column

from sqlalchemy import select, case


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



def majority(query, left, right, choice):
    a, b = column(query.model, left), column(query.model, right)
    g, v = _scope(query, a, b)
    return _filter(query, a, g, func.sum(case((v == choice, 1), else_=0)) * 2 > func.count(v))


def unanimous(query, left, right, choice):
    a, b = column(query.model, left), column(query.model, right)
    g, v = _scope(query, a, b)
    return _filter(query, a, g, func.sum(case((v == choice, 1), else_=0)) == func.count())


def tie(query, left, right, first, second):
    a, b = column(query.model, left), column(query.model, right)
    g, v = _scope(query, a, b)
    if first == second:
        raise ValueError("Candidates must differ")
    x = func.count(case((v == first, 1)))
    y = func.count(case((v == second, 1)))
    return _filter(query, a, g, and_(x > 0, x == y))


def quorum(query, left, right, minimum, fraction):
    a, b = column(query.model, left), column(query.model, right)
    g, v = _scope(query, a, b)
    if minimum <= 0 or not 0 < fraction <= 1:
        raise ValueError("Invalid quorum")
    return _filter(query, a, g, and_(func.count(v) >= minimum, func.count(v) >= fraction * func.count()))


def veto(query, left, right, choice, minimum):
    a, b = column(query.model, left), column(query.model, right)
    g, v = _scope(query, a, b)
    return _filter(query, a, g, func.count(case((v == choice, 1))) >= minimum)
