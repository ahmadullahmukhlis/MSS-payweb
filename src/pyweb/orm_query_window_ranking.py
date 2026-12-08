from sqlalchemy import inspect,func,select

def ranked_records(query,*,fields,order_by,partition_by=(),descending=False,max_rows=1000):
    if type(max_rows) is not int or not 1<=max_rows<=10000:raise ValueError("Invalid row limit")
    fields=tuple(fields)
    partition_by=tuple(partition_by)
    mapped=set(inspect(query.model).column_attrs.keys())
    hidden=set(getattr(query.model,"__hidden__",()))|{"password_hash","digest","secret"}
    if not fields or len(set(fields))!=len(fields) or "row_rank" in fields or not set((*fields,order_by,*partition_by))<=mapped-hidden:raise ValueError("Invalid ranking fields")
    names=tuple(dict.fromkeys((*fields,order_by,*partition_by)))
    base=query._select().with_only_columns(*(getattr(query.model,n).label(n) for n in names),maintain_column_froms=True).subquery()
    ordering=base.c[order_by].desc() if descending else base.c[order_by].asc()
    rank=func.rank().over(partition_by=[base.c[n] for n in partition_by] or None,order_by=ordering).label("row_rank")
    statement=select(*(base.c[n] for n in fields),rank).order_by(rank).limit(max_rows+1)
    rows=query.session.execute(statement).mappings().all()
    if len(rows)>max_rows:raise ValueError("Ranking exceeds limit")
    return [dict(row) for row in rows]
