"""Structured Meilisearch query options, never raw filter expressions.

The index settings must enable the configured fields. These filters refine
search, not authorization: hydrate result IDs through the database policy.
"""
from dataclasses import dataclass
import json
import math
import re


def field_catalog(fields,values):
    if not isinstance(values,(tuple,list)) or len(values)>64:
        raise ValueError("Invalid query field catalog")
    for value in values:
        if not isinstance(value,str) or not re.fullmatch(r"[A-Za-z_][A-Za-z0-9_]{0,119}",value) or value not in fields:
            raise ValueError("Invalid query field")
    if len(set(values))!=len(values):raise ValueError("Duplicate query field")
    return frozenset(values)


@dataclass(frozen=True)
class Filter:
    field:str
    operator:str
    value:object=None


@dataclass(frozen=True)
class Sort:
    field:str
    direction:str="asc"


def _literal(value):
    if type(value) is bool:return "true" if value else "false"
    if type(value) is int and -(2**53-1)<=value<=2**53-1:return str(value)
    if type(value) is float and math.isfinite(value) and abs(value)<=2**53-1:
        return json.dumps(value,allow_nan=False)
    if type(value) is str:
        if len(value)>256 or any(ord(c)<32 or ord(c)==127 or c in ('"','\\') for c in value):
            raise ValueError("Unsupported filter string")
        try:
            if len(value.encode("utf-8"))>1024:raise ValueError("Filter string too large")
        except UnicodeError:raise ValueError("Invalid filter string") from None
        return json.dumps(value,ensure_ascii=False)
    raise ValueError("Invalid filter scalar")


def _expression(row,allowed):
    if not isinstance(row,Filter) or not isinstance(row.field,str) or not re.fullmatch(r"[A-Za-z_][A-Za-z0-9_]{0,119}",row.field) or row.field not in allowed:
        raise ValueError("Unexpected filter field")
    if row.operator in ("IS NULL","IS NOT NULL","EXISTS","NOT EXISTS"):
        if row.value is not None:raise ValueError("Unary filter does not accept a value")
        return row.field+" "+row.operator
    if row.operator in ('IN','NOT IN'):
        if not isinstance(row.value,(list,tuple)) or not 1<=len(row.value)<=50:raise ValueError('Invalid membership filter')
        literals=[_literal(v) for v in row.value]
        if len(set(literals))!=len(literals):raise ValueError('Duplicate membership value')
        return row.field+' '+row.operator+' ['+', '.join(literals)+']'
    if row.operator=='TO':
        if not isinstance(row.value,(list,tuple)) or len(row.value)!=2 or any(type(v) not in (int,float) for v in row.value):raise ValueError('Expected numeric range')
        lower,upper=row.value
        a,b=_literal(lower),_literal(upper)
        if lower>upper:raise ValueError('Reversed numeric range')
        return row.field+' '+a+' TO '+b
    if row.operator not in ("=","!=","<",">","<=",">="):
        raise ValueError("Unsupported filter operator")
    if row.operator in ("<",">","<=",">=") and type(row.value) not in (int,float):
        raise ValueError("Numeric comparison required")
    return row.field+" "+row.operator+" "+_literal(row.value)


def query_options(filterable,sortable,*,filters=(),sort=()):
    if not isinstance(filters,(tuple,list)) or len(filters)>20:
        raise ValueError("Invalid filter selection")
    expressions=[];count=0
    for item in filters:
        if isinstance(item,(tuple,list)):
            if not 1<=len(item)<=10:raise ValueError("Invalid OR group")
            expressions.append([_expression(row,filterable) for row in item])
            count+=len(item)
        else:
            expressions.append(_expression(item,filterable));count+=1
        if count>50:raise ValueError("Too many filter expressions")
    if len(json.dumps(expressions,ensure_ascii=False).encode("utf-8"))>16384:
        raise ValueError("Filter budget exceeded")
    if not isinstance(sort,(tuple,list)) or len(sort)>10:
        raise ValueError("Invalid sort selection")
    ordered=[];seen=set()
    for item in sort:
        if (not isinstance(item,Sort) or not isinstance(item.field,str) or not re.fullmatch(r"[A-Za-z_][A-Za-z0-9_]{0,119}",item.field) or item.field not in sortable
                or item.field in seen or item.direction not in ("asc","desc")):
            raise ValueError("Invalid sort field")
        seen.add(item.field);ordered.append(item.field+":"+item.direction)
    result={}
    if expressions:result["filter"]=expressions
    if ordered:result["sort"]=ordered
    return result
