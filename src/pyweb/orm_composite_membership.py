"""Compose correlated key inventories and null-safe pair matching. Operations return a new scoped Query and never execute it."""

from sqlalchemy import and_, or_
from .orm_tools import column

def _pairs(query, left, right, keys):
    if not isinstance(keys, (list, tuple)) or not 1 <= len(keys) <= 100:
        raise ValueError("Expected 1 to 100 pairs")
    a, b = column(query.model, left), column(query.model, right)
    tests = []
    for key in keys:
        if not isinstance(key, (list, tuple)) or len(key) != 2:
            raise ValueError("Expected a pair")
        tests.append(and_(a.is_not_distinct_from(key[0]), b.is_not_distinct_from(key[1])))
    return or_(*tests)



def include_pairs(query, left, right, keys):
    return query.filter(_pairs(query, left, right, keys))


def exclude_pairs(query, left, right, keys):
    return query.filter(~_pairs(query, left, right, keys))


def undirected_pairs(query, left, right, keys):
    return query.filter(or_(_pairs(query, left, right, keys), _pairs(query, right, left, keys)))


def partial_keys(query, left, right):
    a, b = column(query.model, left), column(query.model, right)
    return query.filter(or_(and_(a.is_(None), b.is_not(None)), and_(a.is_not(None), b.is_(None))))


def split_matches(query, left, right, keys):
    exact = _pairs(query, left, right, keys)
    a, b = column(query.model, left), column(query.model, right)
    return query.filter(~exact, or_(*(a.is_not_distinct_from(x) for x, _ in keys)),
                        or_(*(b.is_not_distinct_from(y) for _, y in keys)))
