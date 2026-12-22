from sqlalchemy import inspect,func,select
from itertools import islice

def ranked_records(query,*,fields,order_by,partition_by=(),descending=False,max_rows=1000,dense=False):
    if type(max_rows) is not int or not 1<=max_rows<=10000 or type(descending) is not bool or type(dense) is not bool:raise ValueError("Invalid ranking policy")
    def names(values):
        if isinstance(values,(str,bytes)):raise ValueError("Invalid field selection")
        rows=tuple(islice(values,101))
        if len(rows)>100 or any(not isinstance(n,str) or not n for n in rows) or len(set(rows))!=len(rows):raise ValueError("Invalid field selection")
        return rows
    fields,partition_by=names(fields),names(partition_by)
    mapped=set(inspect(query.model).column_attrs.keys())
    hidden=set(getattr(query.model,"__hidden__",()))|{"password_hash","digest","secret"}
    if not fields or not isinstance(order_by,str) or "row_rank" in fields or not set((*fields,order_by,*partition_by))<=mapped-hidden:raise ValueError("Invalid ranking fields")
    selected=tuple(dict.fromkeys((*fields,order_by,*partition_by)))
    stmt=query._select().with_only_columns(*(getattr(query.model,n).label(n) for n in selected),maintain_column_froms=True)
    if stmt._limit_clause is None and stmt._offset_clause is None:stmt=stmt.order_by(None)
    base=stmt.subquery()
    ordering=base.c[order_by].desc() if descending else base.c[order_by].asc()
    rank=(func.dense_rank() if dense else func.rank()).over(partition_by=[base.c[n] for n in partition_by] or None,order_by=ordering).label("row_rank")
    statement=select(*(base.c[n] for n in fields),rank).order_by(rank).limit(max_rows+1)
    rows=query.session.execute(statement).mappings().all()
    if len(rows)>max_rows:raise ValueError("Ranking exceeds limit")
    return [dict(row) for row in rows]

def ranking_fields(model,fields,order,partitions):
    mapped=set(inspect(model).column_attrs.keys())-set(getattr(model,"__hidden__",()))-{"password_hash","digest","secret"}
    for rows in (fields,order,partitions):
        if not isinstance(rows,(tuple,list)) or len(rows)>100 or any(not isinstance(k,str) for k in rows) or len(set(rows))!=len(rows):raise ValueError("Invalid ranking fields")
    if not fields or not order or "row_rank" in fields or not set((*fields,*order,*partitions))<=mapped:raise ValueError("Invalid ranking projection")
    return tuple(fields),tuple(order),tuple(partitions)

def ranking_statement(query,fields,order,partitions=(),*,descending=False,kind="row_number"):
    fields,order,partitions=ranking_fields(query.model,fields,order,partitions)
    if type(descending) is not bool or kind not in ("row_number","rank","dense_rank"):raise ValueError("Invalid ranking mode")
    selected=tuple(dict.fromkeys((*fields,*order,*partitions)))
    stmt=query._select().with_only_columns(*(getattr(query.model,k).label(k) for k in selected),maintain_column_froms=True)
    if stmt._limit_clause is None and stmt._offset_clause is None:stmt=stmt.order_by(None)
    sub=stmt.subquery()
    ordering=[sub.c[k].desc() if descending else sub.c[k].asc() for k in order]
    rank=getattr(func,kind)().over(partition_by=[sub.c[k] for k in partitions] or None,order_by=ordering).label("row_rank")
    return select(*(sub.c[k] for k in fields),rank)

def ranking_top_statement(query,fields,order,partitions=(),*,top=1,**options):
    if type(top) is not int or not 1<=top<=10000:raise ValueError("Invalid top count")
    sub=ranking_statement(query,fields,order,partitions,**options).subquery()
    return select(sub).where(sub.c.row_rank<=top).order_by(sub.c.row_rank)

def ranking_top_records(query,fields,order,partitions=(),*,top=1,maximum=1000,**options):
    if type(maximum) is not int or not 1<=maximum<=10000:raise ValueError("Invalid budget")
    stmt=ranking_top_statement(query,fields,order,partitions,top=top,**options).limit(maximum+1)
    rows=query.session.execute(stmt).mappings().all()
    if len(rows)>maximum:raise ValueError("Ranking exceeds budget")
    return tuple(dict(r) for r in rows)

def ranking_group_records(rows,partitions):
    result={}
    for row in rows:result.setdefault(tuple(row[k] for k in partitions),[]).append(dict(row))
    return {k:tuple(v) for k,v in result.items()}

def ranking_require_unique(rows,partitions):
    groups=ranking_group_records(rows,partitions)
    if any(len({r["row_rank"] for r in v})!=len(v) for v in groups.values()):raise ValueError("Ranking ties")
    return groups

def ranking_authorized(query,fields,order,partitions=(),*,actor,authorize,**options):
    from .orm_tools import sync_call
    f,o,p=ranking_fields(query.model,fields,order,partitions)
    if actor is None or not callable(authorize) or any(sync_call(authorize,actor,k) is not True for k in set((*f,*o,*p))):raise PermissionError("Ranking denied")
    return ranking_top_records(query,f,o,p,**options)

def ranking_top_report(query,fields,order,partitions=(),**options):
    if not set(partitions)<=set(fields):raise ValueError("Partition fields must be projected")
    rows=ranking_top_records(query,fields,order,partitions,**options)
    return {"records":rows,"count":len(rows),"partitions":len(ranking_group_records(rows,partitions))}

def ranking_rank_counts(rows):
    from collections import Counter
    return dict(Counter(r["row_rank"] for r in rows))

def ranking_rank_filter(rows,minimum,maximum):
    if type(minimum) is not int or type(maximum) is not int or not 1<=minimum<=maximum:raise ValueError("Invalid rank range")
    return tuple(r for r in rows if minimum<=r["row_rank"]<=maximum)
