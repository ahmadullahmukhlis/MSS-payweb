from sqlalchemy import select,exists,func

def query_exists(session,statement):
    return bool(session.execute(select(exists(statement))).scalar_one())

def query_count(session,statement):
    return session.execute(select(func.count()).select_from((statement if statement._limit_clause is not None or statement._offset_clause is not None else statement.order_by(None)).subquery())).scalar_one()

def require_one(session,statement):
    return session.execute(statement).scalar_one()

def optional_one(session,statement):
    return session.execute(statement).scalar_one_or_none()
