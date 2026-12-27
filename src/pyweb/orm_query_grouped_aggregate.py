from sqlalchemy import inspect,func,select

def grouped_count(query,field,*,max_groups=1000):
    if type(max_groups) is not int or not 1<=max_groups<=10000: raise ValueError("Invalid limit")
    if not isinstance(field,str) or field not in inspect(query.model).column_attrs or field in set(getattr(query.model,"__hidden__",()))|{"password_hash","digest","secret"}: raise ValueError("Invalid grouping field")
    scoped=query._select().with_only_columns(getattr(query.model,field).label("group_value"),maintain_column_froms=True)
    if scoped._limit_clause is None and scoped._offset_clause is None: scoped=scoped.order_by(None)
    sub=scoped.subquery()
    stmt=select(sub.c.group_value,func.count().label("count")).group_by(sub.c.group_value).limit(max_groups+1)
    rows=query.session.execute(stmt).all()
    if len(rows)>max_groups: raise ValueError("Too many groups")
    return [{"value":value,"count":count} for value,count in rows]

def aggregate_metric_specs(model,groups,metrics):
    mapped=set(inspect(model).column_attrs.keys())-set(getattr(model,"__hidden__",()))-{"password_hash","digest","secret"}
    if not isinstance(groups,(list,tuple)) or not 1<=len(groups)<=20 or len(set(groups))!=len(groups) or not set(groups)<=mapped:raise ValueError("Invalid groups")
    if not isinstance(metrics,dict) or not 1<=len(metrics)<=20 or set(groups)&metrics.keys():raise ValueError("Invalid metrics")
    for name,(op,field) in metrics.items():
        if not isinstance(name,str) or not name.isidentifier() or op not in ("count","sum","avg","min","max","count_distinct") or field not in mapped and not(op=="count" and field is None):raise ValueError("Invalid metric")
    return tuple(groups),dict(metrics)

def aggregate_metric_statement(query,groups,metrics):
    groups,metrics=aggregate_metric_specs(query.model,groups,metrics)
    selected=tuple(dict.fromkeys((*groups,*(f for _,f in metrics.values() if f is not None))))
    stmt=query._select().with_only_columns(*(getattr(query.model,n).label(n) for n in selected),maintain_column_froms=True)
    if stmt._limit_clause is None and stmt._offset_clause is None:stmt=stmt.order_by(None)
    sub=stmt.subquery();expressions=[]
    for name,(op,field) in metrics.items():
        expression=func.count() if field is None else (func.count(func.distinct(sub.c[field])) if op=="count_distinct" else getattr(func,op)(sub.c[field]))
        expressions.append(expression.label(name))
    return select(*(sub.c[k] for k in groups),*expressions).group_by(*(sub.c[k] for k in groups))

def aggregate_metric_records(query,groups,metrics,*,maximum=1000):
    if type(maximum) is not int or not 1<=maximum<=10000:raise ValueError("Invalid budget")
    stmt=aggregate_metric_statement(query,groups,metrics).limit(maximum+1)
    rows=query.session.execute(stmt).mappings().all()
    if len(rows)>maximum:raise ValueError("Group budget exceeded")
    return tuple(dict(r) for r in rows)

def aggregate_metric_threshold(query,groups,metrics,metric,minimum,*,maximum=1000):
    if metric not in metrics or type(maximum) is not int or not 1<=maximum<=10000:raise ValueError("Invalid threshold")
    base=aggregate_metric_statement(query,groups,metrics).subquery()
    rows=query.session.execute(select(base).where(base.c[metric]>=minimum).limit(maximum+1)).mappings().all()
    if len(rows)>maximum:raise ValueError("Group budget exceeded")
    return tuple(dict(r) for r in rows)

def aggregate_metric_index(rows,groups):
    result={}
    for row in rows:
        key=tuple(row[k] for k in groups)
        if key in result:raise ValueError("Duplicate group")
        result[key]=dict(row)
    return result

def aggregate_metric_totals(rows,metrics):
    if any(op not in ("count","sum") for op,_ in metrics.values()):raise ValueError("Nonadditive metric")
    return {k:sum(r[k] for r in rows if r[k] is not None) for k in metrics}

def aggregate_metric_report(query,groups,metrics,**options):
    rows=aggregate_metric_records(query,groups,metrics,**options)
    return {"groups":len(rows),"metrics":tuple(metrics),"records":rows}

def aggregate_metric_authorized(query,groups,metrics,*,actor,authorize,**options):
    from .orm_tools import sync_call
    groups,metrics=aggregate_metric_specs(query.model,groups,metrics)
    fields=set(groups)|{v for _,v in metrics.values() if v is not None}
    if actor is None or not callable(authorize) or any(sync_call(authorize,actor,k) is not True for k in fields):raise PermissionError("Metric field denied")
    return aggregate_metric_records(query,list(groups),metrics,**options)

def aggregate_metric_select(rows,metric,*,descending=True,maximum=10):
    if type(descending) is not bool or type(maximum) is not int or not 1<=maximum<=1000:raise ValueError("Invalid selection")
    return tuple(sorted((r for r in rows if r[metric] is not None),key=lambda r:r[metric],reverse=descending)[:maximum])

def aggregate_metric_changes(previous,current,groups,metric):
    a,b=(aggregate_metric_index(rows,groups) for rows in (previous,current))
    return {k:b[k][metric]-a[k][metric] for k in a.keys()&b.keys() if a[k][metric] is not None and b[k][metric] is not None}


def aggregate_metric_page(query,groups,metrics,*,order_metric,descending=True,page=1,per_page=50):
    """Page grouped metrics, retaining the original scoped query."""
    from sqlalchemy import case
    if type(descending) is not bool or type(page) is not int or page<1 or type(per_page) is not int or not 1<=per_page<=1000:
        raise ValueError("Invalid page")
    offset=(page-1)*per_page
    if offset>1000000:raise ValueError("Offset budget exceeded")
    groups,metrics=aggregate_metric_specs(query.model,groups,metrics)
    if order_metric not in metrics:raise ValueError("Unknown metric")
    base=aggregate_metric_statement(query,groups,metrics).subquery()
    value=base.c[order_metric]
    ordering=[case((value.is_(None),1),else_=0),value.desc() if descending else value.asc()]
    for name in groups:
        col=base.c[name]
        ordering.extend([case((col.is_(None),1),else_=0),col.asc()])
    total=query.session.scalar(select(func.count()).select_from(base))
    result=query.session.execute(select(base).order_by(*ordering).offset(offset).limit(per_page)).mappings()
    try:rows=tuple(dict(row) for row in result)
    finally:result.close()
    return {"data":rows,"total":total,"page":page,"per_page":per_page,"has_more":offset+len(rows)<total}
