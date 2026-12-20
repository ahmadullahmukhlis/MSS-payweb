"""Distinguish absent rows from null values without widening query bounds."""
from sqlalchemy import inspect

def scalar_or_missing(query,column):
    if not isinstance(column,str) or not column or column not in inspect(query.model).column_attrs:
        raise ValueError("Unknown mapped column")
    stmt=query._select().with_only_columns(getattr(query.model,column),maintain_column_froms=True)
    clause=stmt._limit_clause
    if clause is None:
        stmt=stmt.limit(2)
    else:
        value=getattr(clause,"value",None)
        if type(value) is not int or value<0:
            raise ValueError("Scalar query requires a literal non-negative limit")
        if value==0:
            return {"found":False,"value":None}
        stmt=stmt.limit(min(value,2))
    rows=list(query.session.execute(stmt))
    if len(rows)>1:
        raise ValueError("Multiple matching records")
    return {"found":bool(rows),"value":rows[0][0] if rows else None}
