from itertools import islice
from sqlalchemy import inspect

def project(query,columns,*,max_rows=1000):
    if isinstance(columns,(str,bytes)):raise ValueError("Expected column collection")
    names=tuple(islice(columns,101))
    if type(max_rows) is not int or not 1<=max_rows<=10000 or not 1<=len(names)<=100 or any(not isinstance(n,str) or not n for n in names) or len(set(names))!=len(names) or not set(names)<=set(inspect(query.model).column_attrs.keys()):raise ValueError("Invalid projection")
    stmt=query._select().with_only_columns(*(getattr(query.model,n) for n in names),maintain_column_froms=True)
    existing=stmt._limit_clause
    cap=max_rows+1
    if existing is not None:
        value=getattr(existing,"value",None)
        if type(value) is not int or value<0:raise ValueError("Unsupported query limit")
        if value==0:return []
        cap=min(cap,value)
    rows=list(query.session.execute(stmt.limit(cap)))
    if len(rows)>max_rows:raise ValueError("Projection exceeds row budget")
    return [dict(zip(names,row)) for row in rows]
