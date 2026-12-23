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

def composite_index(rows,keys,*,unique=False):
    if not isinstance(keys,(tuple,list)) or not keys or len(set(keys))!=len(keys) or type(unique) is not bool: raise ValueError("Invalid keys")
    result={}
    for row in rows:
        key=tuple(row[k] for k in keys)
        if unique and key in result: raise ValueError("Duplicate join key")
        result.setdefault(key,[]).append(row)
    return result

def composite_inner_join(left,right,keys):
    index=composite_index(right,keys)
    return [(r,m) for r in left for m in index.get(tuple(r[k] for k in keys),())]

def one_to_one_join(left,right,key):
    a,b=unique_index(left,key),unique_index(right,key)
    return [(row,b[k]) for k,row in a.items() if k in b]

def many_to_one_join(left,right,key):
    index=unique_index(right,key)
    return [(r,index.get(r[key])) for r in left]

def one_to_many_join(left,right,key):
    index=index_many(right,key)
    return [(r,tuple(matches)) for k,r in unique_index(left,key).items() for matches in [index.get(k,())]]

def join_key_report(left,right,key):
    a,b=index_many(left,key),index_many(right,key)
    return {"left_only":tuple(k for k in a if k not in b),"right_only":tuple(k for k in b if k not in a),"matched":tuple(k for k in a if k in b)}

def bounded_inner_join(left,right,key,*,maximum=1000):
    if type(maximum) is not int or not 0<=maximum<=100000: raise ValueError("Invalid join budget")
    index=index_many(right,key); result=[]
    for row in left:
        matches=index.get(row[key],())
        if len(result)+len(matches)>maximum: raise ValueError("Join output exceeds budget")
        result.extend((row,m) for m in matches)
    return result

def join_require_match(left,right,key):
    index=index_many(right,key); result=[]
    for row in left:
        matches=index.get(row[key])
        if not matches: raise ValueError("Unmatched join key")
        result.extend((row,m) for m in matches)
    return result

def join_project(pairs,left_fields,right_fields):
    if not isinstance(left_fields,(list,tuple)) or not isinstance(right_fields,(list,tuple)) or set(left_fields)&set(right_fields): raise ValueError("Conflicting projections")
    return [{**{k:a[k] if a is not None else None for k in left_fields},**{k:b[k] if b is not None else None for k in right_fields}} for a,b in pairs]

def group_join_count(left,right,key):
    index=index_many(right,key)
    return [(row,len(index.get(row[key],()))) for row in left]
