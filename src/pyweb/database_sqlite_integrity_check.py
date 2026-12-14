from sqlalchemy import text
def quick_check(db,*,max_errors=10):
    if db.engine.dialect.name!="sqlite" or type(max_errors) is not int or not 1<=max_errors<=100:raise ValueError("Invalid SQLite check")
    with db.engine.connect() as conn:
        rows=list(conn.scalars(text("PRAGMA quick_check("+str(max_errors)+")")))
    return {"healthy":rows==["ok"],"reported_errors":0 if rows==["ok"] else len(rows)}
