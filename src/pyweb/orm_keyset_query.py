from sqlalchemy import and_,or_

def apply_keyset(statement, columns, position, *, descending=False, limit=50):
    from itertools import islice
    columns=tuple(islice(columns,17))
    position=tuple(islice(position,17))
    if not 1<=len(columns)<=16 or len(columns)!=len(position) or any(v is None for v in position) or type(descending) is not bool or type(limit) is not int or not 1<=limit<=1000:
        raise ValueError("Invalid keyset")
    terms=[]
    for i,column in enumerate(columns):
        comparison=column<position[i] if descending else column>position[i]
        terms.append(and_(*(columns[j]==position[j] for j in range(i)),comparison))
    return statement.where(or_(*terms)).order_by(None).order_by(*(c.desc() if descending else c.asc() for c in columns)).limit(limit)

def keyset_order(columns,directions):
    from itertools import islice
    columns=tuple(islice(columns,17));directions=tuple(islice(directions,17))
    if not 1<=len(columns)<=16 or len(columns)!=len(directions) or any(v not in ("asc","desc") for v in directions):raise ValueError("Invalid order")
    if len({c.key for c in columns})!=len(columns):raise ValueError("Duplicate sort column")
    return tuple(zip(columns,directions))

def keyset_position(order,position):
    from itertools import islice
    position=tuple(islice(position,17))
    if len(position)!=len(order) or any(v is None for v in position):raise ValueError("Invalid cursor position")
    return position

def keyset_predicate(order,position):
    position=keyset_position(order,position)
    terms=[]
    for i,(column,direction) in enumerate(order):
        cmp=column>position[i] if direction=="asc" else column<position[i]
        terms.append(and_(*(order[j][0]==position[j] for j in range(i)),cmp))
    return or_(*terms)

def keyset_sort(statement,order):
    return statement.order_by(None).order_by(*(c.asc() if d=="asc" else c.desc() for c,d in order))

def keyset_reverse(order):
    return tuple((c,"desc" if d=="asc" else "asc") for c,d in order)

def keyset_statement(statement,columns,directions,*,position=None,limit=50,backward=False):
    if type(limit) is not int or not 1<=limit<=1000 or type(backward) is not bool:raise ValueError("Invalid page policy")
    order=keyset_order(columns,directions)
    if backward:order=keyset_reverse(order)
    if statement._limit_clause is not None or statement._offset_clause is not None:raise ValueError("Expected unpaginated query")
    if position is not None:statement=statement.where(keyset_predicate(order,position))
    return keyset_sort(statement,order).limit(limit+1)

def keyset_row_position(record,order):
    from collections.abc import Mapping
    if not isinstance(record,Mapping):raise TypeError("Expected row")
    return keyset_position(order,[record[c.key] for c,_ in order])

def keyset_read_page(session,statement,columns,directions,*,position=None,limit=50,backward=False):
    order=keyset_order(columns,directions)
    rows=[dict(r) for r in session.execute(keyset_statement(statement,tuple(c for c,d in order),tuple(d for c,d in order),position=position,limit=limit,backward=backward)).mappings()]
    more=len(rows)>limit;rows=rows[:limit]
    if backward:rows.reverse()
    return {"data":rows,"has_more":more,"first":keyset_row_position(rows[0],order) if rows else None,"last":keyset_row_position(rows[-1],order) if rows else None}

def keyset_require_unique_order(columns,directions,tiebreaker):
    order=keyset_order(columns,directions)
    if order[-1][0] is not tiebreaker:raise ValueError("Unique tie breaker required")
    return order

def keyset_token_page(session,statement,columns,directions,codec,*,token=None,limit=50,backward=False):
    position=None if token is None else codec.decode(token)
    result=keyset_read_page(session,statement,columns,directions,position=position,limit=limit,backward=backward)
    result["continuation"]=codec.encode(list(result["first"] if backward else result["last"])) if result["has_more"] else None
    return result
