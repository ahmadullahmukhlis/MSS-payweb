from sqlalchemy import inspect,func,select
def summarize(query,column):
    if column not in inspect(query.model).column_attrs:raise ValueError("Unknown column")
    stmt=query._select().order_by(None).with_only_columns(getattr(query.model,column).label("value")).subquery()
    row=query.session.execute(select(func.count(),func.count(stmt.c.value),func.min(stmt.c.value),func.max(stmt.c.value),func.sum(stmt.c.value))).one()
    return dict(zip(("rows","non_null","min","max","sum"),row))
