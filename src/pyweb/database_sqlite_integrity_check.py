from sqlalchemy import text

def quick_check(db,*,max_errors=10,full=False,include_details=False):
    if db.engine.dialect.name!="sqlite" or type(max_errors) is not int or not 1<=max_errors<=100 or type(full) is not bool or type(include_details) is not bool:raise ValueError("Invalid SQLite check")
    pragma="integrity_check" if full else "quick_check"
    with db.engine.connect() as conn:
        rows=list(conn.scalars(text("PRAGMA "+pragma+"("+str(max_errors)+")")))
    healthy=rows==["ok"]
    result={"healthy":healthy,"reported_errors":0 if healthy else len(rows)}
    if include_details:result["details"]=[] if healthy else [str(row)[:1024] for row in rows[:max_errors]]
    return result
