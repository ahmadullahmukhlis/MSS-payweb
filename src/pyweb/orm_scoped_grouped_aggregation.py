from sqlalchemy import inspect,func,select
def grouped_summary(query,group,amount,*,limit=100):
    columns=inspect(query.model).column_attrs
    if group not in columns or amount not in columns or type(limit) is not int or not 1<=limit<=1000:raise ValueError("Invalid aggregation")
    base=query._select().order_by(None).with_only_columns(getattr(query.model,group).label("group_value"),getattr(query.model,amount).label("amount_value")).subquery()
    statement=select(base.c.group_value,func.count(),func.sum(base.c.amount_value)).group_by(base.c.group_value).order_by(base.c.group_value).limit(limit+1)
    rows=list(query.session.execute(statement))
    if len(rows)>limit:raise ValueError("Group budget exceeded")
    return [{"group":key,"count":count,"sum":total} for key,count,total in rows]
