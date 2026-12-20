from sqlalchemy import inspect

def scalar_or_missing(query,column):
    if not isinstance(column,str) or column not in inspect(query.model).column_attrs:raise ValueError("Unknown mapped column")
    stmt=query._select().with_only_columns(getattr(query.model,column),maintain_column_froms=True)
    existing=stmt._limit_clause
    if existing is not None:
        value=getattr(existing,"value",None)
        if type(value) is not int or value<0:raise ValueError("Unsupported query limit")
        if value==0:return {"found":False,"value":None}
        maximum=min(2,value)
    else:maximum=2
    rows=list(query.session.execute(stmt.limit(maximum)))
    if len(rows)>1:raise ValueError("Multiple matching records")
    return {"found":bool(rows),"value":rows[0][0] if rows else None}
