from sqlalchemy import inspect
def scalar_or_missing(query,column):
    if column not in inspect(query.model).column_attrs:raise ValueError("Unknown mapped column")
    stmt=query._select().with_only_columns(getattr(query.model,column)).limit(2)
    rows=list(query.session.execute(stmt))
    if len(rows)>1:raise ValueError("Multiple matching records")
    return {"found":bool(rows),"value":rows[0][0] if rows else None}
