from sqlalchemy import select,exists,func

def _scalar(session,statement):
    result=session.execute(statement)
    try:return result.scalar_one()
    finally:result.close()

def _scoped(statement):
    if not hasattr(statement,"subquery"):raise TypeError("Expected SELECT statement")
    return statement if any(getattr(statement,k,None) is not None for k in ("_limit_clause","_offset_clause","_fetch_clause")) else statement.order_by(None)

def query_exists(session,statement):
    return bool(_scalar(session,select(exists(_scoped(statement)))))

def query_count(session,statement):
    return _scalar(session,select(func.count()).select_from(_scoped(statement).subquery()))

def require_one(session,statement):
    result=session.execute(statement)
    try:return result.scalar_one()
    finally:result.close()

def optional_one(session,statement):
    result=session.execute(statement)
    try:return result.scalar_one_or_none()
    finally:result.close()

def statement_rows(session,statement,*,maximum=1000):
    if type(maximum) is not int or not 1<=maximum<=10000: raise ValueError("Invalid row budget")
    result=session.execute(select(statement.subquery()).limit(maximum+1)).mappings()
    try:
        rows=result.fetchmany(maximum+1)
        if len(rows)>maximum: raise ValueError("Row budget exceeded")
        return tuple(dict(row) for row in rows)
    finally: result.close()

def statement_empty(session,statement):
    return not query_exists(session,statement)

def statement_at_least(session,statement,count):
    if type(count) is not int or not 0<=count<=10000: raise ValueError("Invalid count")
    if count==0: return True
    sub=select(_scoped(statement).subquery()).limit(count).subquery()
    return _scalar(session,select(func.count()).select_from(sub))==count

def statement_at_most(session,statement,count):
    if type(count) is not int or not 0<=count<10000: raise ValueError("Invalid count")
    return not statement_at_least(session,statement,count+1)

def statement_exact_count(session,statement,count):
    if type(count) is not int or not 0<=count<10000: raise ValueError("Invalid count")
    sub=select(_scoped(statement).subquery()).limit(count+1).subquery()
    return _scalar(session,select(func.count()).select_from(sub))==count

def statement_require_range(session,statement,minimum,maximum):
    if type(minimum) is not int or type(maximum) is not int or not 0<=minimum<=maximum<10000: raise ValueError("Invalid range")
    sub=select(_scoped(statement).subquery()).limit(maximum+1).subquery()
    count=_scalar(session,select(func.count()).select_from(sub))
    if not minimum<=count<=maximum: raise LookupError("Unexpected result count")
    return count

def statement_one_mapping(session,statement):
    result=session.execute(statement).mappings()
    try: return dict(result.one())
    finally: result.close()

def statement_optional_mapping(session,statement):
    result=session.execute(statement).mappings()
    try:
        row=result.one_or_none()
        return None if row is None else dict(row)
    finally: result.close()

def statement_scalar_list(session,statement,*,maximum=1000):
    if len(statement.selected_columns)!=1: raise ValueError("Single column required")
    rows=statement_rows(session,statement,maximum=maximum)
    return tuple(next(iter(row.values())) for row in rows)

def statement_unique_map(session,statement,key,*,maximum=1000):
    if not isinstance(key,str) or key not in statement.selected_columns.keys():raise ValueError("Invalid unique key")
    rows=statement_rows(session,statement,maximum=maximum)
    result={}
    for row in rows:
        value=row[key]
        try:duplicate=value in result
        except TypeError:raise ValueError("Invalid unique key") from None
        if value is None or duplicate:raise ValueError("Invalid unique key")
        result[value]=row
    return result

def statement_cardinality(session,statement,*,maximum=1000):
    """Count only up to the requested threshold plus one, respecting the query window."""
    if type(maximum) is not int or not 0<=maximum<=10000:raise ValueError("Invalid count")
    sub=select(_scoped(statement).subquery()).limit(maximum+1).subquery()
    count=_scalar(session,select(func.count()).select_from(sub))
    return {"count":min(count,maximum),"truncated":count>maximum}

def statement_require_exists(session,statement):
    if not query_exists(session,statement):raise LookupError("No matching row")
    return True
