from sqlalchemy import inspect,func,select

def summarize(query,column,*,include_average=False,include_null_count=False):
    if not isinstance(column,str) or column not in inspect(query.model).column_attrs:raise ValueError("Unknown column")
    if type(include_average) is not bool or type(include_null_count) is not bool:raise ValueError("Invalid summary policy")
    stmt=query._select().with_only_columns(getattr(query.model,column).label("value"),maintain_column_froms=True)
    if stmt._limit_clause is None and stmt._offset_clause is None:stmt=stmt.order_by(None)
    sub=stmt.subquery()
    fields=[func.count(),func.count(sub.c.value),func.min(sub.c.value),func.max(sub.c.value),func.sum(sub.c.value)]
    names=["rows","non_null","min","max","sum"]
    if include_average:fields.append(func.avg(sub.c.value));names.append("average")
    if include_null_count:fields.append(func.count()-func.count(sub.c.value));names.append("null_count")
    return dict(zip(names,query.session.execute(select(*fields)).one()))

def summary_columns(query,columns):
    if not isinstance(columns,(list,tuple)) or not 1<=len(columns)<=32 or any(not isinstance(k,str) or k not in inspect(query.model).column_attrs for k in columns) or len(set(columns))!=len(columns): raise ValueError("Invalid summary columns")
    return tuple(columns)

def summary_statement(query,columns):
    names=summary_columns(query,columns)
    stmt=query._select().with_only_columns(*(getattr(query.model,k).label(f"value_{i}") for i,k in enumerate(names)),maintain_column_froms=True)
    if stmt._limit_clause is None and stmt._offset_clause is None: stmt=stmt.order_by(None)
    sub=stmt.subquery();fields=[func.count()]
    for column in sub.c:
        fields.extend((func.count(column),func.min(column),func.max(column),func.sum(column),func.avg(column)))
    return select(*fields).select_from(sub)

def summarize_columns(query,columns):
    names=summary_columns(query,columns)
    values=query.session.execute(summary_statement(query,names)).one()
    total=values[0]
    result={}
    for i,k in enumerate(names):
        non_null,low,high,total_value,average=values[1+5*i:6+5*i]
        result[k]={"rows":total,"non_null":non_null,"null_count":total-non_null,"min":low,"max":high,"sum":total_value,"average":average}
    return result

def summarize_null_ratios(query,columns):
    return {k:r["null_count"]/r["rows"] if r["rows"] else None for k,r in summarize_columns(query,columns).items()}

def summarize_non_null_coverage(query,columns):
    return {k:r["non_null"]/r["rows"] if r["rows"] else None for k,r in summarize_columns(query,columns).items()}

def summarize_sum_defaults(query,columns,*,default=0):
    return {k:default if r["sum"] is None else r["sum"] for k,r in summarize_columns(query,columns).items()}

def summarize_ranges(query,columns):
    return {k:(r["min"],r["max"]) for k,r in summarize_columns(query,columns).items()}

def summarize_require_coverage(query,minimums):
    if not isinstance(minimums,dict) or not minimums or any(type(v) not in (int,float) or not 0<=v<=1 for v in minimums.values()): raise ValueError("Invalid coverage thresholds")
    coverage=summarize_non_null_coverage(query,list(minimums))
    if any(coverage[k] is None or coverage[k]<v for k,v in minimums.items()): raise ValueError("Coverage requirement unmet")
    return coverage

def summarize_authorized(query,columns,*,actor,authorize):
    from .orm_tools import sync_call
    names=summary_columns(query,columns)
    if actor is None or not callable(authorize) or any(sync_call(authorize,actor,k) is not True for k in names): raise PermissionError("Summary denied")
    return summarize_columns(query,names)

def summary_compare(before,after):
    if not isinstance(before,dict) or not isinstance(after,dict) or before.keys()!=after.keys(): raise ValueError("Summary scope changed")
    return {k:{"row_delta":after[k]["rows"]-before[k]["rows"],"non_null_delta":after[k]["non_null"]-before[k]["non_null"],"sum_delta":None if before[k]["sum"] is None or after[k]["sum"] is None else after[k]["sum"]-before[k]["sum"]} for k in before}


def summarize_authorized_coverage(query,minimums,*,actor,authorize):
    """Check field completeness only after authorizing all selected columns."""
    from .orm_tools import sync_call
    if not isinstance(minimums,dict) or not minimums or any(type(v) not in (int,float) or not 0<=v<=1 for v in minimums.values()):
        raise ValueError("Invalid coverage thresholds")
    minimums=dict(minimums)
    names=summary_columns(query,list(minimums))
    if actor is None or not callable(authorize) or any(sync_call(authorize,actor,k) is not True for k in names):
        raise PermissionError("Summary denied")
    return summarize_require_coverage(query,minimums)
