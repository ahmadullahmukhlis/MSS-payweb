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

def window_fields(query,fields,order_by,partition_by):
    def names(values):
        if isinstance(values,(str,bytes)):raise ValueError("Invalid field inventory")
        rows=tuple(islice(values,101))
        if len(rows)>100 or any(not isinstance(k,str) or not k for k in rows) or len(rows)!=len(set(rows)):raise ValueError("Invalid field inventory")
        return rows
    fields,order_by,partition_by=map(names,(fields,order_by,partition_by))
    allowed=set(inspect(query.model).column_attrs.keys())-set(getattr(query.model,"__hidden__",()))-{"password_hash","digest","secret"}
    if not fields or not order_by or "window_value" in fields or not set((*fields,*order_by,*partition_by))<=allowed:raise ValueError("Invalid window fields")
    return fields,order_by,partition_by

def window_base(query,fields,order_by,partition_by):
    fields,order_by,partition_by=window_fields(query,fields,order_by,partition_by)
    names=tuple(dict.fromkeys((*fields,*order_by,*partition_by)))
    stmt=query._select().with_only_columns(*(getattr(query.model,n).label(n) for n in names),maintain_column_froms=True)
    if stmt._limit_clause is None and stmt._offset_clause is None:stmt=stmt.order_by(None)
    return stmt.subquery()

def window_statement(query,*,fields,order_by,partition_by=(),kind="row_number",descending=False,value_field=None,preceding=None,buckets=None):
    if type(descending) is not bool:raise ValueError("Invalid direction")
    fields,order_by,partition_by=window_fields(query,fields,order_by,partition_by)
    if kind not in ("row_number","rank","dense_rank","running_sum","running_count","lag","lead","moving_avg","moving_sum","ntile"):raise ValueError("Unsupported window function")
    if kind in ("running_sum","lag","lead","moving_avg","moving_sum") and value_field not in fields:raise ValueError("Value field must be selected")
    if kind in ("moving_avg","moving_sum"):
        if type(preceding) is not int or not 0<=preceding<=1000:raise ValueError("Invalid moving window")
    elif preceding is not None:raise ValueError("Unexpected moving window")
    if kind=="ntile":
        if type(buckets) is not int or not 1<=buckets<=1000:raise ValueError("Invalid bucket count")
    elif buckets is not None:raise ValueError("Unexpected bucket count")
    base=window_base(query,fields,order_by,partition_by)
    ordering=[base.c[k].desc() if descending else base.c[k].asc() for k in order_by]
    options={"partition_by":[base.c[k] for k in partition_by] or None,"order_by":ordering}
    if kind=="running_sum":expr=func.sum(base.c[value_field]).over(**options,rows=(None,0))
    elif kind in ("moving_avg","moving_sum"):
        operation=func.avg if kind=="moving_avg" else func.sum
        expr=operation(base.c[value_field]).over(**options,rows=(-preceding,0))
    elif kind=="ntile":expr=func.ntile(buckets).over(**options)
    elif kind=="running_count":expr=func.count().over(**options,rows=(None,0))
    elif kind=="lag":expr=func.lag(base.c[value_field]).over(**options)
    elif kind=="lead":expr=func.lead(base.c[value_field]).over(**options)
    else:expr={"row_number":func.row_number,"rank":func.rank,"dense_rank":func.dense_rank}[kind]().over(**options)
    return select(*(base.c[k] for k in fields),expr.label("window_value")).order_by(*(base.c[k] for k in partition_by),*ordering)

def window_records(query,*,max_rows=1000,**options):
    if type(max_rows) is not int or not 1<=max_rows<=10000:raise ValueError("Invalid row limit")
    rows=query.session.execute(window_statement(query,**options).limit(max_rows+1)).mappings().all()
    if len(rows)>max_rows:raise ValueError("Window row budget exceeded")
    return [dict(row) for row in rows]

def window_row_numbers(query,**options):
    return window_records(query,kind="row_number",**options)

def window_running_totals(query,*,value_field,**options):
    return window_records(query,kind="running_sum",value_field=value_field,**options)

def window_running_counts(query,**options):
    return window_records(query,kind="running_count",**options)

def window_lag(query,*,value_field,**options):
    return window_records(query,kind="lag",value_field=value_field,**options)

def window_lead(query,*,value_field,**options):
    return window_records(query,kind="lead",value_field=value_field,**options)

def window_top_n(query,*,n,max_rows=1000,**options):
    if type(n) is not int or not 1<=n<=1000 or type(max_rows) is not int or not 1<=max_rows<=10000:raise ValueError("Invalid top-N policy")
    if not set(options.get("partition_by",()))<=set(options["fields"]):raise ValueError("Partition fields must be projected")
    ranked=window_statement(query,kind="row_number",**options).order_by(None).subquery()
    rows=query.session.execute(select(ranked).where(ranked.c.window_value<=n).order_by(*(ranked.c[k] for k in options.get("partition_by",())),ranked.c.window_value).limit(max_rows+1)).mappings().all()
    if len(rows)>max_rows:raise ValueError("Window row budget exceeded")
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
