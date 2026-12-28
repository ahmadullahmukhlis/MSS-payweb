from collections.abc import Mapping
from itertools import islice

def null_filter_inventory(columns,filters):
    if isinstance(filters,(str,bytes,Mapping)):raise ValueError("Invalid null filters")
    try:rows=tuple(islice(iter(filters),51))
    except TypeError:raise ValueError("Invalid null filters") from None
    if len(rows)>50 or any(not isinstance(row,(tuple,list)) or len(row)!=2 for row in rows):raise ValueError("Invalid null filters")
    seen=set();result=[]
    for name,is_null in rows:
        if not isinstance(name,str) or not name or name not in columns or type(is_null) is not bool or name in seen:
            raise ValueError("Invalid null filter")
        seen.add(name);result.append((name,is_null))
    return tuple(result)

def apply_null_filters(statement,columns,filters):
    rows=null_filter_inventory(columns,filters)
    return statement.where(*(columns[name].is_(None) if is_null else columns[name].is_not(None) for name,is_null in rows))

def null_field_selection(columns,fields):
    if not isinstance(fields,(tuple,list)) or not 1<=len(fields)<=50 or any(not isinstance(k,str) or not k or k not in columns for k in fields) or len(set(fields))!=len(fields):raise ValueError("Invalid fields")
    return tuple(columns[k] for k in fields)

def null_any(statement,columns,fields):
    from sqlalchemy import or_
    return statement.where(or_(*(c.is_(None) for c in null_field_selection(columns,fields))))

def null_all(statement,columns,fields):
    return statement.where(*(c.is_(None) for c in null_field_selection(columns,fields)))

def nonnull_any(statement,columns,fields):
    from sqlalchemy import or_
    return statement.where(or_(*(c.is_not(None) for c in null_field_selection(columns,fields))))

def nonnull_all(statement,columns,fields):
    return statement.where(*(c.is_not(None) for c in null_field_selection(columns,fields)))

def null_safe_equals(column,value):
    return column.is_not_distinct_from(value)

def null_safe_not_equals(column,value):
    return column.is_distinct_from(value)

def null_sort(column,*,descending=False,nulls_first=False):
    if type(descending) is not bool or type(nulls_first) is not bool:raise ValueError("Invalid ordering")
    order=column.desc() if descending else column.asc()
    return order.nulls_first() if nulls_first else order.nulls_last()

def null_coalesce_column(column,default):
    from sqlalchemy import func
    if default is None:raise ValueError("Non-null default required")
    return func.coalesce(column,default)

def null_model_filters(query,filters):
    from sqlalchemy import inspect
    mapped=set(inspect(query.model).column_attrs.keys())-set(getattr(query.model,"__hidden__",()))-{"password_hash","digest","secret"}
    columns={k:getattr(query.model,k) for k in mapped}
    rows=null_filter_inventory(columns,filters)
    return apply_null_filters(query._select(),columns,rows)


def null_pattern_counts(session,statement,columns,fields):
    """Count complete, partial and entirely null rows of a scoped projection."""
    from sqlalchemy import select,func,case,and_,or_
    null_field_selection(columns,fields)
    source=statement.with_only_columns(*(columns[key].label(key) for key in fields),maintain_column_froms=True).subquery()
    selected=[source.c[key] for key in fields]
    complete=and_(*(column.is_not(None) for column in selected))
    empty=and_(*(column.is_(None) for column in selected))
    partial=and_(or_(*(column.is_(None) for column in selected)),or_(*(column.is_not(None) for column in selected)))
    stmt=select(func.count().label("total"),func.count(case((complete,1))).label("complete"),
                func.count(case((partial,1))).label("partial"),func.count(case((empty,1))).label("empty")).select_from(source)
    result=session.execute(stmt)
    try:return dict(result.mappings().one())
    finally:result.close()


def null_pattern_filter(statement,columns,fields,pattern):
    """Filter for all present, all null or partially populated field sets."""
    from sqlalchemy import and_,or_
    selected=null_field_selection(columns,fields)
    if pattern=="complete":condition=and_(*(c.is_not(None) for c in selected))
    elif pattern=="empty":condition=and_(*(c.is_(None) for c in selected))
    elif pattern=="partial":condition=and_(or_(*(c.is_(None) for c in selected)),or_(*(c.is_not(None) for c in selected)))
    else:raise ValueError("Invalid null pattern")
    return statement.where(condition)

def null_authorized_filters(statement,columns,filters,*,actor,authorize):
    """Authorize every selected field before applying any filter."""
    from .orm_tools import sync_call
    rows=null_filter_inventory(columns,filters)
    if actor is None or not callable(authorize) or any(sync_call(authorize,actor,name) is not True for name,_ in rows):
        raise PermissionError("Null filter denied")
    return apply_null_filters(statement,columns,rows)

def null_count_expression(columns,fields):
    from sqlalchemy import case
    selected=null_field_selection(columns,fields)
    return sum(case((c.is_(None),1),else_=0) for c in selected)

def null_count_filter(statement,columns,fields,*,minimum=0,maximum=None):
    selected=null_field_selection(columns,fields)
    maximum=len(selected) if maximum is None else maximum
    if type(minimum) is not int or type(maximum) is not int or not 0<=minimum<=maximum<=len(selected):
        raise ValueError("Invalid null count bounds")
    count=null_count_expression(columns,fields)
    return statement.where(count.between(minimum,maximum))

def null_count_histogram(session,statement,columns,fields):
    from sqlalchemy import select,func
    count=null_count_expression(columns,fields).label("null_count")
    source=statement.with_only_columns(count,maintain_column_froms=True).subquery()
    result=session.execute(select(source.c.null_count,func.count()).group_by(source.c.null_count).order_by(source.c.null_count))
    try:return dict(result.all())
    finally:result.close()

def _null_source(statement,columns,fields):
    names=tuple(fields)
    null_field_selection(columns,names)
    projected=statement.with_only_columns(*(columns[k].label(k) for k in names),maintain_column_froms=True)
    if all(v is None for v in (projected._limit_clause,projected._offset_clause,projected._fetch_clause)):
        projected=projected.order_by(None)
    return names,projected.subquery()

def null_field_coverage(session,statement,columns,fields):
    """Count missing and present values for every field in the scoped row window."""
    from sqlalchemy import select,func
    null_field_selection(columns,fields)
    names,source=_null_source(statement,columns,fields)
    result=session.execute(select(func.count(),*(func.count(source.c[k]) for k in names)).select_from(source))
    try:row=result.one()
    finally:result.close()
    total=row[0]
    return {k:{"total":total,"present":value,"missing":total-value} for k,value in zip(names,row[1:])}

def null_required_fields(session,statement,columns,fields,*,maximum_missing=0):
    if type(maximum_missing) is not int or not 0<=maximum_missing<=1000000000:raise ValueError("Invalid missing budget")
    report=null_field_coverage(session,statement,columns,fields)
    if any(row["missing"]>maximum_missing for row in report.values()):raise ValueError("Required fields missing")
    return report

def null_authorized_coverage(session,statement,columns,fields,*,actor,authorize):
    from .orm_tools import sync_call
    null_field_selection(columns,fields);names=tuple(fields)
    snapshot={k:columns[k] for k in names}
    if actor is None or not callable(authorize) or any(sync_call(authorize,actor,k) is not True for k in names):raise PermissionError("Null coverage denied")
    return null_field_coverage(session,statement,snapshot,names)

def null_missing_pairs(session,statement,columns,fields,*,maximum=20):
    """Count rows with both fields missing for each distinct pair."""
    from itertools import combinations
    from sqlalchemy import select,func,case,and_
    null_field_selection(columns,fields)
    if type(maximum) is not int or not 2<=maximum<=20 or not 2<=len(fields)<=maximum:raise ValueError("Invalid pair inventory")
    names,source=_null_source(statement,columns,fields)
    pairs=tuple(combinations(names,2))
    result=session.execute(select(*(func.count(case((and_(source.c[a].is_(None),source.c[b].is_(None)),1))) for a,b in pairs)).select_from(source))
    try:values=result.one()
    finally:result.close()
    return dict(zip(pairs,values))

def null_coverage_diff(previous,current):
    """Report changes in missing counts without exposing row values."""
    def validate(report):
        if not isinstance(report,dict) or not 1<=len(report)<=50:raise ValueError("Invalid coverage report")
        for key,row in report.items():
            if not isinstance(key,str) or not isinstance(row,dict) or set(row)!={"total","present","missing"} or any(type(v) is not int or v<0 for v in row.values()) or row["present"]+row["missing"]!=row["total"]:raise ValueError("Invalid coverage row")
    validate(previous);validate(current)
    if previous.keys()!=current.keys():raise ValueError("Coverage fields changed")
    return {k:current[k]["missing"]-previous[k]["missing"] for k in previous}
