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

def group_fields(query,fields):
    cols=set(inspect(query.model).column_attrs.keys())
    if isinstance(fields,str): raise ValueError('Expected group fields')
    fields=tuple(fields)
    if not fields or len(fields)>8 or len(set(fields))!=len(fields) or not set(fields)<=cols: raise ValueError('Invalid group fields')
    return fields

def metric_spec(query,metrics,*,groups=()):
    columns=set(inspect(query.model).column_attrs.keys())
    if not isinstance(metrics,dict) or not 1<=len(metrics)<=32: raise ValueError('Invalid metrics')
    for alias,spec in metrics.items():
        if not isinstance(alias,str) or not alias.isidentifier() or alias in groups or not isinstance(spec,(list,tuple)) or len(spec)!=2: raise ValueError('Invalid metric')
        op,col=spec
        if op not in ('count','sum','avg','min','max','distinct','nulls') or (col is None and op!='count') or (col is not None and col not in columns): raise ValueError('Invalid metric field')
    return dict(metrics)

def metric_expression(base,operation,column):
    if operation=='count': return func.count() if column is None else func.count(base.c[column])
    col=base.c[column]
    if operation=='distinct': return func.count(col.distinct())
    if operation=='nulls': return func.count()-func.count(col)
    if operation not in ('sum','avg','min','max'): raise ValueError('Invalid operation')
    return getattr(func,operation)(col)

def group_metric_statement(query,groups,metrics,*,minimum=None):
    groups=group_fields(query,groups); metrics=metric_spec(query,metrics,groups=groups)
    names=tuple(dict.fromkeys((*groups,*(col for _,col in metrics.values() if col is not None))))
    stmt=query._select().with_only_columns(*(getattr(query.model,c).label(c) for c in names),maintain_column_froms=True)
    if stmt._limit_clause is None and stmt._offset_clause is None: stmt=stmt.order_by(None)
    base=stmt.subquery()
    expressions={alias:metric_expression(base,*spec) for alias,spec in metrics.items()}
    keys=[base.c[c] for c in groups]
    result=select(*keys,*(v.label(k) for k,v in expressions.items())).select_from(base).group_by(*keys)
    if minimum is not None:
        alias,threshold=minimum
        if alias not in expressions or type(threshold) not in (int,float): raise ValueError('Invalid minimum')
        result=result.having(expressions[alias]>=threshold)
    return result.order_by(*keys)

def group_metrics(query,groups,metrics,*,limit=100,minimum=None):
    if type(limit) is not int or not 1<=limit<=1000: raise ValueError('Invalid group budget')
    stmt=group_metric_statement(query,groups,metrics,minimum=minimum)
    rows=query.session.execute(stmt.limit(limit+1)).mappings().all()
    if len(rows)>limit: raise ValueError('Group budget exceeded')
    return [dict(r) for r in rows]

def group_counts(query,groups,*,limit=100):
    return group_metrics(query,groups,{'row_count':('count',None)},limit=limit)

def group_distinct_counts(query,groups,column,*,limit=100):
    return group_metrics(query,groups,{'distinct_count':('distinct',column)},limit=limit)

def group_null_counts(query,groups,column,*,limit=100):
    return group_metrics(query,groups,{'null_count':('nulls',column)},limit=limit)

def group_average(query,groups,column,*,limit=100):
    return group_metrics(query,groups,{'average':('avg',column)},limit=limit)

def group_having_count(query,groups,minimum,*,limit=100):
    if type(minimum) is not int or minimum<1: raise ValueError('Invalid minimum count')
    return group_metrics(query,groups,{'row_count':('count',None)},minimum=('row_count',minimum),limit=limit)
