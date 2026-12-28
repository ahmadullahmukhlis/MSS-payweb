from sqlalchemy import inspect,select,func,case

def _scope(query,fields):
    names=distinct_fields(query,fields)
    statement=query._select().with_only_columns(*(getattr(query.model,k).label(k) for k in names),maintain_column_froms=True)
    if all(v is None for v in (statement._limit_clause,statement._offset_clause,statement._fetch_clause)):statement=statement.order_by(None)
    return statement.subquery()

def _order(columns):
    return tuple(value for c in columns for value in (case((c.is_(None),1),else_=0),c.asc()))

def _read_rows(session,statement):
    result=session.execute(statement)
    try:return result.all()
    finally:result.close()

def distinct_count(query,field,*,include_null=False):
    return distinct_count_by(query,[field],include_null=include_null)

def distinct_count_by(query,fields,*,include_null=False):
    if type(include_null) is not bool:raise ValueError("Invalid null policy")
    columns=tuple(_scope(query,fields).c)
    selected=select(*columns).distinct()
    if not include_null:selected=selected.where(*(c.is_not(None) for c in columns))
    return query.session.scalar(select(func.count()).select_from(selected.subquery()))

def distinct_fields(query,fields):
    mapped=set(inspect(query.model).column_attrs.keys())-set(getattr(query.model,"__hidden__",()))-{"password_hash","digest","secret"}
    if not isinstance(fields,(list,tuple)) or not 1<=len(fields)<=16 or any(not isinstance(k,str) or k not in mapped for k in fields) or len(set(fields))!=len(fields):raise ValueError("Invalid distinct fields")
    return tuple(fields)

def distinct_frequency_statement(query,fields,*,include_null=False):
    names=distinct_fields(query,fields)
    if type(include_null) is not bool: raise ValueError("Invalid null policy")
    sub=_scope(query,names);columns=tuple(sub.c)
    result=select(*columns,func.count().label(None)).group_by(*columns)
    if not include_null: result=result.where(*(c.is_not(None) for c in columns))
    return result,columns

def distinct_frequencies(query,fields,*,include_null=False,minimum=1,limit=100):
    if type(minimum) is not int or minimum<1 or type(limit) is not int or not 1<=limit<=1000: raise ValueError("Invalid frequency budget")
    stmt,columns=distinct_frequency_statement(query,fields,include_null=include_null)
    rows=_read_rows(query.session,stmt.having(func.count()>=minimum).order_by(*_order(columns)).limit(limit+1))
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
    rows=_read_rows(query.session,stmt.order_by(func.count().desc(),*_order(columns)).limit(limit))
    return tuple({"values":tuple(row[:-1]),"count":row[-1]} for row in rows)

def distinct_singletons(query,fields,*,include_null=False,limit=100):
    if type(limit) is not int or not 1<=limit<=1000: raise ValueError("Invalid limit")
    stmt,columns=distinct_frequency_statement(query,fields,include_null=include_null)
    rows=_read_rows(query.session,stmt.having(func.count()==1).order_by(*_order(columns)).limit(limit+1))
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

def distinct_frequency_page(query,fields,*,include_null=False,minimum=1,page=1,per_page=50):
    if type(minimum) is not int or minimum<1 or type(page) is not int or page<1 or type(per_page) is not int or not 1<=per_page<=1000:raise ValueError("Invalid frequency page")
    offset=(page-1)*per_page
    if offset>1000000:raise ValueError("Page exceeds budget")
    stmt,columns=distinct_frequency_statement(query,fields,include_null=include_null)
    stmt=stmt.having(func.count()>=minimum)
    total=query.session.scalar(select(func.count()).select_from(stmt.subquery()))
    rows=_read_rows(query.session,stmt.order_by(func.count().desc(),*_order(columns)).offset(offset).limit(per_page))
    return {"data":tuple({"values":tuple(r[:-1]),"count":r[-1]} for r in rows),"total":total,"page":page,"per_page":per_page,"has_next":offset+per_page<total}

def distinct_authorized_coverage(query,fields,*,actor,authorize,include_null=False):
    from .orm_tools import sync_call
    names=distinct_fields(query,fields)
    if actor is None or not callable(authorize) or any(sync_call(authorize,actor,n) is not True for n in names):raise PermissionError("Distinct projection denied")
    return distinct_frequency_coverage(query,names,include_null=include_null)
