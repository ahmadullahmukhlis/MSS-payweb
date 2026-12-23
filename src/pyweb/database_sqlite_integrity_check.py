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

def sqlite_foreign_key_enabled(db):
    if db.engine.dialect.name!="sqlite": raise ValueError("SQLite required")
    with db.engine.connect() as c: return bool(c.exec_driver_sql("PRAGMA foreign_keys").scalar_one())

def sqlite_foreign_key_violations(db,*,maximum=100):
    if db.engine.dialect.name!="sqlite" or type(maximum) is not int or not 1<=maximum<=10000: raise ValueError("Invalid check")
    with db.engine.connect() as c:
        result=c.exec_driver_sql("PRAGMA foreign_key_check")
        try:
            rows=result.fetchmany(maximum+1)
            return {"violations":tuple({"table":r[0],"rowid":r[1],"parent":r[2],"key":r[3]} for r in rows[:maximum]),"more":len(rows)>maximum}
        finally: result.close()

def sqlite_require_integrity(db,*,full=False):
    report=quick_check(db,full=full)
    if not report["healthy"]: raise RuntimeError("Database integrity check failed")
    return report

def sqlite_require_foreign_keys(db):
    report=sqlite_foreign_key_violations(db)
    if report["violations"] or report["more"]: raise RuntimeError("Foreign key violations")
    return True

def sqlite_maintenance_report(db):
    if db.engine.dialect.name!="sqlite": raise ValueError("SQLite required")
    with db.engine.connect() as c:
        return {k:c.exec_driver_sql("PRAGMA "+k).scalar_one() for k in ("page_size","page_count","freelist_count","user_version")}

def sqlite_allocated_bytes(db):
    row=sqlite_maintenance_report(db)
    return row["page_size"]*row["page_count"]

def sqlite_unused_bytes(db):
    row=sqlite_maintenance_report(db)
    return row["page_size"]*row["freelist_count"]

def sqlite_journal_mode(db):
    if db.engine.dialect.name!="sqlite": raise ValueError("SQLite required")
    with db.engine.connect() as c: return str(c.exec_driver_sql("PRAGMA journal_mode").scalar_one())

def sqlite_health_report(db):
    integrity=quick_check(db);foreign=sqlite_foreign_key_violations(db)
    return {"healthy":integrity["healthy"] and not foreign["violations"] and not foreign["more"],"integrity":integrity,"foreign_keys":foreign,"foreign_keys_enabled":sqlite_foreign_key_enabled(db)}

def sqlite_require_schema_version(db,expected):
    if type(expected) is not int or expected<0: raise ValueError("Invalid version")
    actual=sqlite_maintenance_report(db)["user_version"]
    if actual!=expected: raise RuntimeError("Schema version mismatch")
    return actual
