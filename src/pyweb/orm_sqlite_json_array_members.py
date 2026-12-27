"""SQLite JSON1 typed array membership and positional search. Operations return a new scoped Query and never execute it."""

from sqlalchemy import and_, func
from .orm_tools import column

from sqlalchemy import case, select


def _source(query, field):
    if query.session.get_bind().dialect.name != "sqlite":
        raise ValueError("Expected SQLite JSON1")
    raw = column(query.model, field)
    doc = case((func.json_valid(raw) == 1, raw), else_=None)
    items = func.json_each(doc).table_valued("key", "value", "type", "atom", "fullkey", "parent")
    valid = func.json_type(doc) == "array"
    return valid, items


def _has(items, condition):
    return select(1).select_from(items).where(condition).exists()


def _match(c, value):
    if value is None:
        return c.type == "null"
    if type(value) is bool:
        return c.type == ("true" if value else "false")
    kind = {int: "integer", str: "text"}.get(type(value))
    if not kind:
        raise ValueError("Expected integer, string, boolean or null")
    return and_(c.type == kind, c.atom == value)



def has_scalar(query, field, value):
    valid, items = _source(query, field)
    c = items.c
    return query.filter(valid, _has(items, _match(c, value)))


def contains_all(query, field, values):
    valid, items = _source(query, field)
    c = items.c
    if not isinstance(values, (list, tuple)) or not 1 <= len(values) <= 32:
        raise ValueError("Expected 1 to 32 values")
    return query.filter(valid, *(_has(items, _match(c, v)) for v in values))


def at_index(query, field, index, value):
    valid, items = _source(query, field)
    c = items.c
    return query.filter(valid, _has(items, and_(c.key == index, _match(c, value))))


def repeated(query, field, value):
    valid, items = _source(query, field)
    c = items.c
    count = select(func.count()).select_from(items).where(_match(c, value)).scalar_subquery()
    return query.filter(valid, count > 1)


def only_kind(query, field, kind):
    valid, items = _source(query, field)
    c = items.c
    return query.filter(valid, ~_has(items, c.type != kind), _has(items, c.type == kind))
