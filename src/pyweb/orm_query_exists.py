from sqlalchemy import select,exists,func

def query_exists(session,statement):
    return bool(session.execute(select(exists(statement))).scalar_one())

def query_count(session,statement):
    return session.execute(select(func.count()).select_from((statement if statement._limit_clause is not None or statement._offset_clause is not None or statement._fetch_clause is not None else statement.order_by(None)).subquery())).scalar_one()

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
    sub=select(statement.subquery()).limit(count).subquery()
    return session.scalar(select(func.count()).select_from(sub))==count

def statement_at_most(session,statement,count):
    if type(count) is not int or not 0<=count<10000: raise ValueError("Invalid count")
    return not statement_at_least(session,statement,count+1)

def statement_exact_count(session,statement,count):
    if type(count) is not int or not 0<=count<10000: raise ValueError("Invalid count")
    sub=select(statement.subquery()).limit(count+1).subquery()
    return session.scalar(select(func.count()).select_from(sub))==count

def statement_require_range(session,statement,minimum,maximum):
    if type(minimum) is not int or type(maximum) is not int or not 0<=minimum<=maximum<10000: raise ValueError("Invalid range")
    sub=select(statement.subquery()).limit(maximum+1).subquery()
    count=session.scalar(select(func.count()).select_from(sub))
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
    rows=statement_rows(session,statement,maximum=maximum)
    result={}
    for row in rows:
        if key not in row or row[key] is None or row[key] in result: raise ValueError("Invalid unique key")
        result[row[key]]=row
    return result
