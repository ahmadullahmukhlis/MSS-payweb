from sqlalchemy import text

def read_report(db,statement,parameters=None,*,limit=1000):
    from sqlalchemy.sql import Select
    if not isinstance(statement,Select):raise TypeError("Expected SQLAlchemy SELECT")
    if type(limit) is not int or not 1<=limit<=10000:raise ValueError("Invalid row limit")
    with db.transaction() as session:
        if db.engine.dialect.name=="postgresql":session.execute(text("SET TRANSACTION READ ONLY"))
        rows=session.execute(statement.limit(limit+1),parameters or {}).mappings().all()
        if len(rows)>limit:raise ValueError("Report exceeds row limit")
        return [dict(row) for row in rows]
