def apply_sort(statement, columns, fields, *, tie_breaker=None, nulls=None):
    if nulls not in (None,'first','last'):raise ValueError('Invalid null ordering')
    fields=sort_inventory(columns,fields)
    seen=set()
    expressions=[]
    for name,descending in fields:
        if not isinstance(name,str) or name not in columns or name in seen or type(descending) is not bool:
            raise ValueError("Invalid sort field")
        seen.add(name)
        column=columns[name]
        expression=column.desc() if descending else column.asc()
        if nulls=='first':expression=expression.nulls_first()
        elif nulls=='last':expression=expression.nulls_last()
        expressions.append(expression)
    ties=() if tie_breaker is None else (tie_breaker,) if isinstance(tie_breaker,str) else tie_breaker
    if not isinstance(ties,(list,tuple)) or len(ties)>20 or any(not isinstance(key,str) or key not in columns for key in ties) or len(set(ties))!=len(ties):
        raise ValueError("Invalid tie breaker")
    for key in ties:
        if key not in seen:
            expression=columns[key].asc()
            if nulls=='first':expression=expression.nulls_first()
            elif nulls=='last':expression=expression.nulls_last()
            expressions.append(expression)
    return statement.order_by(None).order_by(*expressions)


def sort_inventory(columns,fields):
    from itertools import islice
    from collections.abc import Mapping
    from sqlalchemy.sql.base import ColumnCollection
    if not isinstance(columns,(Mapping,ColumnCollection)) or isinstance(fields,(str,bytes,Mapping)):
        raise ValueError('Invalid sort inventory')
    try:rows=tuple(islice(iter(fields),21))
    except TypeError:raise ValueError('Invalid sort inventory') from None
    if len(rows)>20 or any(not isinstance(row,(tuple,list)) or len(row)!=2 for row in rows):
        raise ValueError('Invalid sort inventory')
    rows=tuple((n,d) for n,d in rows)
    if any(not isinstance(n,str) or not n or n not in columns or type(d) is not bool for n,d in rows) or len({n for n,d in rows})!=len(rows):raise ValueError('Invalid sort inventory')
    return rows


def parse_sort(columns,value):
    if not isinstance(value,str) or len(value)>1024: raise ValueError('Invalid sort')
    if not value: return ()
    return sort_inventory(columns,((v[1:] if v.startswith('-') else v,v.startswith('-')) for v in value.split(',')))


def sort_document(columns,rows):
    if not isinstance(rows,(list,tuple)) or len(rows)>20 or any(not isinstance(r,dict) or set(r)!={'field','descending'} for r in rows): raise ValueError('Invalid sort document')
    return sort_inventory(columns,((r['field'],r['descending']) for r in rows))


def sort_request(statement,columns,value,**options):
    return apply_sort(statement,columns,parse_sort(columns,value),**options)


def sort_allowed(columns,fields,allowed):
    rows=sort_inventory(columns,fields)
    if not isinstance(allowed,(tuple,list,set,frozenset)) or len(allowed)>1000 or any(not isinstance(k,str) or k not in columns for k in allowed):
        raise ValueError('Invalid allowed sort fields')
    if not {k for k,_ in rows}<=set(allowed):raise PermissionError('Sort denied')
    return rows


def sort_with_default(columns,fields,default):
    rows=sort_inventory(columns,fields)
    return rows or sort_inventory(columns,default)


def reverse_sort(columns,fields):
    return tuple((k,not v) for k,v in sort_inventory(columns,fields))


def stable_sort_fields(columns,fields,tie_breaker):
    rows=sort_inventory(columns,fields)
    keys=(tie_breaker,) if isinstance(tie_breaker,str) else tie_breaker
    if not isinstance(keys,(list,tuple)) or not 1<=len(keys)<=20 or any(not isinstance(k,str) or k not in columns for k in keys) or len(set(keys))!=len(keys):raise ValueError('Invalid tie breaker')
    present=dict(rows)
    return sort_inventory(columns,[*rows,*((key,False) for key in keys if key not in present)])


def sort_to_parameter(columns,fields):
    rows=sort_inventory(columns,fields)
    if any(name.startswith('-') or ',' in name for name,_ in rows):raise ValueError('Unserializable sort field')
    value=','.join(('-' if desc else '')+name for name,desc in rows)
    if len(value)>1024:raise ValueError('Sort parameter exceeds budget')
    return value


def sort_policy_query(statement,columns,value,*,allowed,default=(),tie_breaker=None,nulls=None):
    rows=sort_allowed(columns,sort_with_default(columns,parse_sort(columns,value),default),allowed)
    return apply_sort(statement,columns,rows,tie_breaker=tie_breaker,nulls=nulls)

def append_sort(statement,columns,fields,*,nulls=None):
    """Append validated ordering without replacing earlier query ordering."""
    rows=sort_inventory(columns,fields)
    if nulls not in (None,'first','last'):raise ValueError('Invalid null ordering')
    expressions=[]
    for name,descending in rows:
        expression=columns[name].desc() if descending else columns[name].asc()
        if nulls=='first':expression=expression.nulls_first()
        elif nulls=='last':expression=expression.nulls_last()
        expressions.append(expression)
    return statement.order_by(*expressions)
