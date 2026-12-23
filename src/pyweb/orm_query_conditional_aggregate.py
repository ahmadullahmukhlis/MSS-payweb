from sqlalchemy import select,func,case,inspect

def conditional_counts(query,conditions,*,include_total=False):
    if not isinstance(conditions,dict) or not 1<=len(conditions)<=32 or type(include_total) is not bool:raise ValueError("Invalid conditions")
    keys=inspect(query.model).primary_key
    if len(keys)!=1:raise ValueError("Single primary key required")
    if any(not isinstance(name,str) or not name.isidentifier() or len(name)>63 for name in conditions) or (include_total and "total" in conditions):raise ValueError("Invalid label")
    key=keys[0]
    scoped=query._select().with_only_columns(key,maintain_column_froms=True).subquery()
    fields=[func.count(case((predicate,1))).label(name) for name,predicate in conditions.items()]
    if include_total:fields.append(func.count().label("total"))
    stmt=select(*fields).select_from(query.model).where(key.in_(select(list(scoped.c)[0])))
    return dict(query.session.execute(stmt).mappings().one())

def conditional_scope(query):
    keys=inspect(query.model).primary_key
    if len(keys)!=1: raise ValueError("Single primary key required")
    key=keys[0];scoped=query._select().with_only_columns(key,maintain_column_froms=True).subquery()
    return key.in_(select(list(scoped.c)[0]))

def conditional_metric_statement(query,metrics):
    from .orm_tools import predicate as checked_predicate
    if not isinstance(metrics,dict) or not 1<=len(metrics)<=32 or any(not isinstance(k,str) or not k.isidentifier() or len(k)>63 for k in metrics): raise ValueError("Invalid metrics")
    columns=inspect(query.model).column_attrs;fields=[]
    for name,spec in metrics.items():
        if not isinstance(spec,(tuple,list)) or len(spec)!=3: raise ValueError("Invalid metric")
        op,column,predicate=spec;predicate=checked_predicate(predicate)
        if op=="count" and column is None: expr=func.count(case((predicate,1)))
        else:
            if op not in ("sum","avg","min","max","count") or not isinstance(column,str) or column not in columns: raise ValueError("Invalid metric column")
            value=case((predicate,getattr(query.model,column)))
            expr=getattr(func,op)(value)
        fields.append(expr.label(name))
    return select(*fields).select_from(query.model).where(conditional_scope(query))

def conditional_metrics(query,metrics):
    return dict(query.session.execute(conditional_metric_statement(query,metrics)).mappings().one())

def conditional_sums(query,field,conditions):
    if not isinstance(conditions,dict): raise ValueError("Invalid conditions")
    return conditional_metrics(query,{k:("sum",field,v) for k,v in conditions.items()})

def conditional_averages(query,field,conditions):
    if not isinstance(conditions,dict): raise ValueError("Invalid conditions")
    return conditional_metrics(query,{k:("avg",field,v) for k,v in conditions.items()})

def conditional_non_null_counts(query,field,conditions):
    if not isinstance(conditions,dict): raise ValueError("Invalid conditions")
    return conditional_metrics(query,{k:("count",field,v) for k,v in conditions.items()})

def conditional_ranges(query,field,condition):
    return conditional_metrics(query,{"min":("min",field,condition),"max":("max",field,condition)})

def conditional_percentages(query,conditions):
    rows=conditional_counts(query,conditions,include_total=True);total=rows.pop("total")
    return {k:v/total if total else None for k,v in rows.items()}

def conditional_count_gate(query,conditions,minimums):
    if not isinstance(minimums,dict) or not isinstance(conditions,dict) or not minimums.keys()<=conditions.keys() or any(type(v) is not int or v<0 for v in minimums.values()): raise ValueError("Invalid thresholds")
    rows=conditional_counts(query,conditions)
    return {"counts":rows,"ready":all(rows[k]>=v for k,v in minimums.items())}

def conditional_authorized_metrics(query,metrics,*,actor,authorize):
    from .orm_tools import sync_call
    statement=conditional_metric_statement(query,metrics)
    if actor is None or not callable(authorize) or any(sync_call(authorize,actor,name,spec[0],spec[1]) is not True for name,spec in metrics.items()): raise PermissionError("Metric denied")
    return dict(query.session.execute(statement).mappings().one())
