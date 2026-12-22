"""Explicit relational operations for collections of mappings."""
from collections import defaultdict


def index_many(rows, key):
    result = defaultdict(list)
    for row in rows:
        result[row[key]].append(row)
    return dict(result)


def inner_join(left, right, key):
    index = index_many(right, key)
    return [(row, match) for row in left for match in index.get(row[key], ())]


def left_join(left, right, key):
    index = index_many(right, key)
    return [(row, match) for row in left
            for match in index.get(row[key], (None,))]


def right_join(left, right, key):
    return [(a, b) for b, a in left_join(right, left, key)]


def full_join(left, right, key):
    left, right = list(left), list(right)
    keys = {row[key] for row in left}
    return left_join(left, right, key) + [
        (None, row) for row in right if row[key] not in keys]


def semi_join(left, right, key):
    keys = {row[key] for row in right}
    return [row for row in left if row[key] in keys]


def anti_join(left, right, key):
    keys = {row[key] for row in right}
    return [row for row in left if row[key] not in keys]


def cross_join(left, right):
    right = tuple(right)
    return [(a, b) for a in left for b in right]


def unique_index(rows, key):
    result = {}
    for row in rows:
        value = row[key]
        if value in result:
            raise ValueError("Duplicate join key")
        result[value] = row
    return result


def join_cardinality(left, right, key):
    a, b = index_many(left, key), index_many(right, key)
    return sum(len(rows) * len(b.get(value, ())) for value, rows in a.items())
