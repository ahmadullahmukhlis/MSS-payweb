"""SQLite JSON1 object shape and duplicate-key validation. Operations return a new scoped Query and never execute it."""

from sqlalchemy import and_, func
from .orm_tools import column

from sqlalchemy import case, select


def _source(query, field):
    if query.session.get_bind().dialect.name != "sqlite":
        raise ValueError("Expected SQLite JSON1")
    raw = column(query.model, field)
    doc = case((func.json_valid(raw) == 1, raw), else_=None)
    items = func.json_each(doc).table_valued("key", "value", "type", "atom", "fullkey", "parent")
    valid = func.json_type(doc) == "object"
    return valid, items


def _has(items, condition):
    return select(1).select_from(items).where(condition).exists()


def _keys(keys):
    if not isinstance(keys, (list, tuple)) or not 1 <= len(keys) <= 32 or not all(isinstance(k, str) for k in keys):
        raise ValueError("Invalid key inventory")
    return keys



def requires(query, field, keys):
    valid, items = _source(query, field)
    c = items.c
    return query.filter(valid, *(_has(items, c.key == k) for k in _keys(keys)))


def unknown_keys(query, field, allowed):
    valid, items = _source(query, field)
    c = items.c
    return query.filter(valid, _has(items, c.key.not_in(_keys(allowed))))


def explicit_null(query, field, key):
    valid, items = _source(query, field)
    c = items.c
    return query.filter(valid, _has(items, and_(c.key == key, c.type == "null")))


def absent(query, field, key):
    valid, items = _source(query, field)
    c = items.c
    return query.filter(valid, ~_has(items, c.key == key))


def duplicate_keys(query, field):
    valid, items = _source(query, field)
    c = items.c
    duplicates = select(c.key).select_from(items).group_by(c.key).having(func.count() > 1)
    return query.filter(valid, duplicates.exists())
