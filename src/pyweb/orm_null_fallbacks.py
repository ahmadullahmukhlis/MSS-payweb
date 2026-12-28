"""Filter fallback chains by resolved value, source priority, conflict, absence and redundancy. Operations return a new scoped Query and never execute it."""

from sqlalchemy import and_, or_, func
from .orm_tools import column

from itertools import combinations


def _fields(query, fields):
    if not isinstance(fields, (tuple, list)) or not 2 <= len(fields) <= 16 or len(set(fields)) != len(fields):
        raise ValueError("Expected 2 to 16 distinct columns")
    return [column(query.model, key) for key in fields]



def resolved(query, fields, value):
    return query.filter(func.coalesce(*_fields(query, fields)) == value)


def uses_source(query, fields, source):
    cols = _fields(query, fields)
    i = fields.index(source)
    return query.filter(*(c.is_(None) for c in cols[:i]), cols[i].is_not(None))


def conflicting(query, fields):
    pairs = combinations(_fields(query, fields), 2)
    return query.filter(or_(*(a != b for a, b in pairs)))


def missing_or_default(query, fields, default):
    cols = _fields(query, fields)
    return query.filter(and_(*(or_(c.is_(None), c == default) for c in cols)))


def redundant(query, fields):
    pairs = combinations(_fields(query, fields), 2)
    return query.filter(or_(*(a == b for a, b in pairs)))
