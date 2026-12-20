from sqlalchemy import inspect
from itertools import islice

def scalar_subquery(query,field,*,single_row=False,correlate=None):
    if not isinstance(field,str) or field not in inspect(query.model).column_attrs:raise ValueError("Unknown mapped field")
    if type(single_row) is not bool:raise ValueError("Invalid scalar policy")
    stmt=query._select().with_only_columns(getattr(query.model,field),maintain_column_froms=True)
    if single_row:
        old=stmt._limit_clause
        value=getattr(old,"value",None)
        if old is not None and (type(value) is not int or value<0):raise ValueError("Unsupported query limit")
        stmt=stmt.limit(1 if old is None else min(1,value))
    if correlate is not None:
        if isinstance(correlate,(str,bytes)):raise ValueError("Invalid correlation targets")
        items=tuple(islice(correlate,33))
        if len(items)>32:raise ValueError("Too many correlation targets")
        stmt=stmt.correlate(*items) if items else stmt.correlate(None)
    return stmt.scalar_subquery()
