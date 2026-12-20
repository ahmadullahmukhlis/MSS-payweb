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
