"""Audit identifier remapping for lost keys, merges, splits, swaps and repeated mappings. Operations return a new scoped Query and never execute it."""

from sqlalchemy import func
from .orm_tools import column

from sqlalchemy import select


def _source(query, a, b):
    return query._select().with_only_columns(a.label("old"), b.label("new"), maintain_column_froms=True).subquery()



def lost(query, left, right):
    a, b = column(query.model, left), column(query.model, right)
    return query.filter(a.is_not(None), b.is_(None))


def merged(query, left, right):
    a, b = column(query.model, left), column(query.model, right)
    source = _source(query, a, b)
    merged = select(source.c.new).group_by(source.c.new).having(func.count(func.distinct(source.c.old)) > 1)
    return query.filter(b.in_(merged))


def split(query, left, right):
    a, b = column(query.model, left), column(query.model, right)
    source = _source(query, a, b)
    split = select(source.c.old).group_by(source.c.old).having(func.count(func.distinct(source.c.new)) > 1)
    return query.filter(a.in_(split))


def swapped(query, left, right):
    a, b = column(query.model, left), column(query.model, right)
    source = _source(query, a, b)
    reverse = select(1).select_from(source).where(source.c.old == b, source.c.new == a)
    return query.filter(a != b, reverse.exists())


def duplicates(query, left, right):
    a, b = column(query.model, left), column(query.model, right)
    source = _source(query, a, b)
    matches = select(func.count()).select_from(source).where(source.c.old == a, source.c.new == b)
    return query.filter(matches.scalar_subquery() > 1)
