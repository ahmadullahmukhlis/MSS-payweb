from sqlalchemy import inspect,select,func

def distinct_count(query,field,*,include_null=False):
    if not isinstance(field,str) or field not in inspect(query.model).column_attrs:raise ValueError("Unknown field")
    if type(include_null) is not bool:raise ValueError("Invalid null policy")
    stmt=query._select().with_only_columns(getattr(query.model,field),maintain_column_froms=True)
    if stmt._limit_clause is None and stmt._offset_clause is None:stmt=stmt.order_by(None)
    sub=stmt.subquery()
    column=list(sub.c)[0]
    selected=select(column).distinct()
    if not include_null:selected=selected.where(column.is_not(None))
    return query.session.scalar(select(func.count()).select_from(selected.subquery()))


def distinct_count_by(query,fields,*,include_null=False):
    if not isinstance(fields,(list,tuple)) or not 1<=len(fields)<=16 or any(not isinstance(field,str) for field in fields) or len(set(fields))!=len(fields):
        raise ValueError("Invalid distinct fields")
    if type(include_null) is not bool:raise ValueError("Invalid null policy")
    mapper=inspect(query.model)
    if any(field not in mapper.column_attrs for field in fields):raise ValueError("Unknown field")
    stmt=query._select().with_only_columns(*(getattr(query.model,field) for field in fields),maintain_column_froms=True)
    if stmt._limit_clause is None and stmt._offset_clause is None:stmt=stmt.order_by(None)
    columns=tuple(stmt.subquery().c)
    selected=select(*columns).distinct()
    if not include_null:selected=selected.where(*(column.is_not(None) for column in columns))
    return query.session.scalar(select(func.count()).select_from(selected.subquery()))

def distinct_fields(query,fields):
    if not isinstance(fields,(list,tuple)) or not 1<=len(fields)<=16 or any(not isinstance(k,str) or k not in inspect(query.model).column_attrs for k in fields) or len(set(fields))!=len(fields): raise ValueError("Invalid distinct fields")
    return tuple(fields)

def distinct_frequency_statement(query,fields,*,include_null=False):
    names=distinct_fields(query,fields)
    if type(include_null) is not bool: raise ValueError("Invalid null policy")
    stmt=query._select().with_only_columns(*(getattr(query.model,k).label(k) for k in names),maintain_column_froms=True)
    if stmt._limit_clause is None and stmt._offset_clause is None: stmt=stmt.order_by(None)
    sub=stmt.subquery();columns=tuple(sub.c)
    result=select(*columns,func.count().label(None)).group_by(*columns)
    if not include_null: result=result.where(*(c.is_not(None) for c in columns))
    return result,columns

def distinct_frequencies(query,fields,*,include_null=False,minimum=1,limit=100):
    if type(minimum) is not int or minimum<1 or type(limit) is not int or not 1<=limit<=1000: raise ValueError("Invalid frequency budget")
    stmt,columns=distinct_frequency_statement(query,fields,include_null=include_null)
    rows=query.session.execute(stmt.having(func.count()>=minimum).order_by(*(c.asc().nulls_last() for c in columns)).limit(limit+1)).all()
    if len(rows)>limit: raise ValueError("Distinct group budget exceeded")
    return tuple({"values":tuple(row[:-1]),"count":row[-1]} for row in rows)

def duplicate_groups(query,fields,*,include_null=False,limit=100):
    return distinct_frequencies(query,fields,include_null=include_null,minimum=2,limit=limit)

def distinct_has_duplicates(query,fields,*,include_null=False):
    stmt,columns=distinct_frequency_statement(query,fields,include_null=include_null)
    return query.session.scalar(select(stmt.having(func.count()>1).exists())) is True

def distinct_require_unique(query,fields,*,include_null=False):
    if distinct_has_duplicates(query,fields,include_null=include_null): raise ValueError("Duplicate values")
    return True

def distinct_frequency_total(query,fields,*,include_null=False):
    stmt,_=distinct_frequency_statement(query,fields,include_null=include_null)
    sub=stmt.subquery()
    # Refer to the final selected column by position to avoid a mapped-name collision.
    return int(query.session.scalar(select(func.coalesce(func.sum(list(sub.c)[-1]),0))))

def distinct_most_common(query,fields,*,include_null=False,limit=10):
    if type(limit) is not int or not 1<=limit<=100: raise ValueError("Invalid limit")
    stmt,columns=distinct_frequency_statement(query,fields,include_null=include_null)
    rows=query.session.execute(stmt.order_by(func.count().desc(),*(c.asc().nulls_last() for c in columns)).limit(limit)).all()
    return tuple({"values":tuple(row[:-1]),"count":row[-1]} for row in rows)

def distinct_singletons(query,fields,*,include_null=False,limit=100):
    if type(limit) is not int or not 1<=limit<=1000: raise ValueError("Invalid limit")
    stmt,columns=distinct_frequency_statement(query,fields,include_null=include_null)
    rows=query.session.execute(stmt.having(func.count()==1).order_by(*(c.asc().nulls_last() for c in columns)).limit(limit+1)).all()
    if len(rows)>limit: raise ValueError("Distinct group budget exceeded")
    return tuple(tuple(r[:-1]) for r in rows)

def distinct_authorized_frequencies(query,fields,*,actor,authorize,**options):
    from .orm_tools import sync_call
    names=distinct_fields(query,fields)
    if actor is None or not callable(authorize) or any(sync_call(authorize,actor,n) is not True for n in names): raise PermissionError("Distinct projection denied")
    return distinct_frequencies(query,names,**options)


def distinct_frequency_coverage(query,fields,*,include_null=False):
    """Summarize distinct groups and duplicates without transferring raw values."""
    from sqlalchemy import case
    statement,_=distinct_frequency_statement(query,fields,include_null=include_null)
    sub=statement.subquery()
    count=list(sub.c)[-1]
    report=select(func.count().label("groups"),
                  func.coalesce(func.sum(count),0).label("rows"),
                  func.count(case((count==1,1))).label("singleton_groups"),
                  func.count(case((count>1,1))).label("duplicate_groups"),
                  func.coalesce(func.sum(case((count>1,count-1),else_=0)),0).label("duplicate_rows"))
    result=query.session.execute(report)
    try:return dict(result.mappings().one())
    finally:result.close()
