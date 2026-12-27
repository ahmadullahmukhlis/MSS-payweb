"""SQLite JSON1 recursive descendant search without dynamic SQL paths. Operations return a new scoped Query and never execute it."""

from sqlalchemy import and_, func
from .orm_tools import column

from sqlalchemy import case, select


def _source(query, field):
    if query.session.get_bind().dialect.name != "sqlite":
        raise ValueError("Expected SQLite JSON1")
    raw = column(query.model, field)
    doc = case((func.json_valid(raw) == 1, raw), else_=None)
    items = func.json_tree(doc).table_valued("key", "value", "type", "atom", "fullkey", "parent")
    valid = doc.is_not(None)
    return valid, items


def _has(items, condition):
    return select(1).select_from(items).where(condition).exists()




def descendant_key(query, field, key):
    valid, items = _source(query, field)
    c = items.c
    return query.filter(valid, _has(items, and_(c.parent.is_not(None), c.key == key)))


def string_fragment(query, field, text):
    valid, items = _source(query, field)
    c = items.c
    return query.filter(valid, _has(items, and_(c.type == "text", func.instr(c.atom, text) > 0)))


def numeric_leaf(query, field, low, high):
    valid, items = _source(query, field)
    c = items.c
    return query.filter(valid, _has(items, and_(c.type.in_(("integer", "real")), c.atom.between(low, high))))


def path_type(query, field, path, kind):
    valid, items = _source(query, field)
    c = items.c
    return query.filter(valid, _has(items, and_(c.fullkey == path, c.type == kind)))


def leaf_budget_exceeded(query, field, limit):
    valid, items = _source(query, field)
    c = items.c
    count = select(func.count()).select_from(items).where(c.type.not_in(("object", "array"))).scalar_subquery()
    return query.filter(valid, count > limit)
