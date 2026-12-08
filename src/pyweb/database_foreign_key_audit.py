from sqlalchemy import text

def audit_foreign_keys(db,*,limit=100):
    if type(limit) is not int or not 1<=limit<=1000:raise ValueError("Invalid audit limit")
    if db.engine.dialect.name!="sqlite":raise NotImplementedError("SQLite required")
    with db.engine.connect() as conn:
        rows=conn.execute(text("PRAGMA foreign_key_check")).fetchmany(limit+1)
    return {"violations":[{"table":r[0],"rowid":r[1],"parent":r[2],"constraint":r[3]} for r in rows[:limit]],"truncated":len(rows)>limit}
