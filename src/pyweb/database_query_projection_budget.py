from sqlalchemy import inspect
from itertools import islice

def project(query,columns,*,max_rows=1000,max_columns=128):
    if type(max_rows) is not int or not 1<=max_rows<=10000 or type(max_columns) is not int or not 1<=max_columns<=1000 or isinstance(columns,(str,bytes)):
        raise ValueError("Invalid projection budget")
    try: names=tuple(islice(columns,max_columns+1))
    except TypeError as exc: raise ValueError("Invalid column inventory") from exc
    if not 1<=len(names)<=max_columns or any(not isinstance(n,str) or not n for n in names) or len(set(names))!=len(names) or not set(names)<=set(inspect(query.model).column_attrs.keys()):
        raise ValueError("Invalid projection")
    stmt=query._select().with_only_columns(*(getattr(query.model,n) for n in names),maintain_column_froms=True)
    clause=stmt._limit_clause
    if clause is None: stmt=stmt.limit(max_rows+1)
    else:
        value=getattr(clause,"value",None)
        if type(value) is not int or value<0: raise ValueError("Invalid query limit")
        if value==0: return []
        stmt=stmt.limit(min(value,max_rows+1))
    rows=list(query.session.execute(stmt))
    if len(rows)>max_rows:raise ValueError("Projection exceeds row budget")
    return [dict(zip(names,row)) for row in rows]
