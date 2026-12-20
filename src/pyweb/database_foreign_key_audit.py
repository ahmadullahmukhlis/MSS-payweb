from sqlalchemy import text

def audit_foreign_keys(db,*,limit=100):
    if type(limit) is not int or not 1<=limit<=1000:raise ValueError("Invalid audit limit")
    if db.engine.dialect.name!="sqlite":raise NotImplementedError("SQLite required")
    with db.engine.connect() as conn:
        rows=conn.execute(text("PRAGMA foreign_key_check")).fetchmany(limit+1)
    return {"violations":[{"table":r[0],"rowid":r[1],"parent":r[2],"constraint":r[3]} for r in rows[:limit]],"truncated":len(rows)>limit}

def validate_audit_report(report):
    if not isinstance(report,dict) or type(report.get("truncated")) is not bool or not isinstance(report.get("violations"),list) or len(report["violations"])>1000:raise ValueError("Invalid audit report")
    for row in report["violations"]:
        if not isinstance(row,dict) or not isinstance(row.get("table"),str) or not isinstance(row.get("parent"),str) or type(row.get("constraint")) is not int or (row.get("rowid") is not None and type(row["rowid"]) is not int):raise ValueError("Invalid foreign key violation")
    return report

def violation_count(report):
    return len(validate_audit_report(report)["violations"])

def affected_tables(report):
    return tuple(sorted({r["table"] for r in validate_audit_report(report)["violations"]}))

def parent_tables(report):
    return tuple(sorted({r["parent"] for r in validate_audit_report(report)["violations"]}))

def violations_for_table(report,table):
    return tuple(r for r in validate_audit_report(report)["violations"] if r["table"]==table)

def constraint_counts(report):
    from collections import Counter
    return dict(Counter((r["table"],r["parent"],r["constraint"]) for r in validate_audit_report(report)["violations"]))

def audit_is_clean(report):
    return not validate_audit_report(report)["truncated"] and violation_count(report)==0

def require_clean_foreign_keys(db,*,limit=100):
    if not audit_is_clean(audit_foreign_keys(db,limit=limit)):raise RuntimeError("Foreign key audit failed or incomplete")
    return True

def audit_summary(report):
    return {"count":violation_count(report),"affected_tables":affected_tables(report),"parents":parent_tables(report),"complete":not report["truncated"]}

def foreign_key_report(db,*,limit=100):
    raw=audit_foreign_keys(db,limit=limit)
    return {"summary":audit_summary(raw),"violations":raw["violations"]}

