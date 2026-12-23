from sqlalchemy import inspect,func,select
def grouped_summary(query,group,amount,*,limit=100,include_non_null=False):
    columns=inspect(query.model).column_attrs
    if not isinstance(group,str) or not isinstance(amount,str) or group not in columns or amount not in columns or type(limit) is not int or not 1<=limit<=1000 or type(include_non_null) is not bool:raise ValueError("Invalid aggregation")
    stmt=query._select().with_only_columns(getattr(query.model,group).label("group_value"),getattr(query.model,amount).label("amount_value"),maintain_column_froms=True)
    if stmt._limit_clause is None and stmt._offset_clause is None:stmt=stmt.order_by(None)
    base=stmt.subquery()
    fields=[base.c.group_value,func.count(),func.sum(base.c.amount_value)]
    if include_non_null:fields.append(func.count(base.c.amount_value))
    statement=select(*fields).group_by(base.c.group_value).order_by(base.c.group_value).limit(limit+1)
    rows=list(query.session.execute(statement))
    if len(rows)>limit:raise ValueError("Group budget exceeded")
    names=["group","count","sum"]+(["non_null"] if include_non_null else [])
    return [dict(zip(names,row)) for row in rows]

def grouped_fields(query,groups,amount):
    if not isinstance(groups,(tuple,list)) or not 1<=len(groups)<=8 or any(not isinstance(k,str) for k in groups) or len(set(groups))!=len(groups) or not isinstance(amount,str): raise ValueError("Invalid grouping")
    columns=inspect(query.model).column_attrs
    if any(k not in columns for k in (*groups,amount)): raise ValueError("Unknown field")
    return tuple(groups)

def grouped_base(query,groups,amount):
    groups=grouped_fields(query,groups,amount)
    stmt=query._select().with_only_columns(*(getattr(query.model,k).label(f"group_{i}") for i,k in enumerate(groups)),getattr(query.model,amount).label("amount_value"),maintain_column_froms=True)
    if stmt._limit_clause is None and stmt._offset_clause is None: stmt=stmt.order_by(None)
    base=stmt.subquery()
    return base,tuple(base.c[f"group_{i}"] for i in range(len(groups)))

def grouped_statistics(query,groups,amount,*,limit=100,minimum_count=1,include_null=True):
    if type(limit) is not int or not 1<=limit<=1000 or type(minimum_count) is not int or minimum_count<1 or type(include_null) is not bool: raise ValueError("Invalid summary policy")
    base,columns=grouped_base(query,groups,amount);value=base.c.amount_value
    stmt=select(*columns,func.count(),func.count(value),func.sum(value),func.avg(value),func.min(value),func.max(value)).group_by(*columns).having(func.count()>=minimum_count)
    if not include_null: stmt=stmt.where(*(c.is_not(None) for c in columns))
    rows=query.session.execute(stmt.order_by(*(c.asc().nulls_last() for c in columns)).limit(limit+1)).all()
    if len(rows)>limit: raise ValueError("Group budget exceeded")
    size=len(columns)
    return tuple({"group":dict(zip(groups,r[:size])),**dict(zip(("count","non_null","sum","average","min","max"),r[size:]))} for r in rows)

def grouped_null_counts(query,groups,amount,**options):
    return tuple({"group":r["group"],"null_count":r["count"]-r["non_null"]} for r in grouped_statistics(query,groups,amount,**options))

def grouped_average(query,groups,amount,**options):
    return tuple({"group":r["group"],"average":r["average"]} for r in grouped_statistics(query,groups,amount,**options))

def grouped_sum_range(query,groups,amount,minimum,maximum,**options):
    if minimum>maximum: raise ValueError("Invalid sum range")
    return tuple(r for r in grouped_statistics(query,groups,amount,**options) if r["sum"] is not None and minimum<=r["sum"]<=maximum)

def grouped_top_sum(query,groups,amount,*,limit=10):
    if type(limit) is not int or not 1<=limit<=100: raise ValueError("Invalid limit")
    base,columns=grouped_base(query,groups,amount);total=func.sum(base.c.amount_value)
    stmt=select(*columns,total).group_by(*columns).having(func.count(base.c.amount_value)>0).order_by(total.desc(),*(c.asc().nulls_last() for c in columns)).limit(limit)
    return tuple({"group":dict(zip(groups,r[:-1])),"sum":r[-1]} for r in query.session.execute(stmt))

def grouped_count_inventory(query,groups,amount,*,include_null=True):
    if type(include_null) is not bool: raise ValueError("Invalid null policy")
    base,columns=grouped_base(query,groups,amount)
    stmt=select(*columns).distinct()
    if not include_null: stmt=stmt.where(*(c.is_not(None) for c in columns))
    return query.session.scalar(select(func.count()).select_from(stmt.subquery()))

def grouped_require_budget(query,groups,amount,*,maximum=100):
    if type(maximum) is not int or not 1<=maximum<=1000: raise ValueError("Invalid budget")
    count=grouped_count_inventory(query,groups,amount)
    if count>maximum: raise ValueError("Group budget exceeded")
    return count

def grouped_authorized_statistics(query,groups,amount,*,actor,authorize,**options):
    from .orm_tools import sync_call
    groups=grouped_fields(query,groups,amount)
    if actor is None or not callable(authorize) or any(sync_call(authorize,actor,k) is not True for k in (*groups,amount)): raise PermissionError("Grouping denied")
    return grouped_statistics(query,groups,amount,**options)
