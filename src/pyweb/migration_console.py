"""Migration CLI summaries that do not expose SQL or database credentials."""
import sqlite3
from sqlalchemy.exc import OperationalError

def migration_success(names):
    if not names:
        return "Nothing to migrate. All migrations are up to date."
    return "Migrations applied: "+str(len(names))+"\n"+"\n".join("  Applied "+name for name in names)

def migration_failure(exc):
    if isinstance(exc,OperationalError):
        original=exc.orig
        if isinstance(original,sqlite3.Error):
            code=getattr(original,"sqlite_errorcode",0) or 0
            if code & 255 in (sqlite3.SQLITE_BUSY,sqlite3.SQLITE_LOCKED):
                return "Migration failed: SQLite is busy or locked. Close other writers and retry. Run pyweb migrate:status before retrying."
            if "cannot start a transaction within a transaction" in str(original).lower():
                return "Migration failed: SQLite transaction initialization conflict. Upgrade MSS-PyWeb and retry. Run pyweb migrate:status before retrying."
    return "Migration failed ("+type(exc).__name__+"). Check pyweb migrate:status and database configuration. Use pyweb --debug migrate for diagnostic details; do not share sensitive SQL."

def migration_error_category(exc):
    if isinstance(exc,OperationalError):
        original=exc.orig
        if isinstance(original,sqlite3.Error):
            code=getattr(original,"sqlite_errorcode",0) or 0
            if code&255 in (sqlite3.SQLITE_BUSY,sqlite3.SQLITE_LOCKED):return "sqlite_locked"
            if "cannot start a transaction within a transaction" in str(original).lower():return "sqlite_nested_transaction"
        return "database_operational"
    return "migration_error"

def migration_error_report(exc):
    if not isinstance(exc,Exception):raise TypeError("Expected exception")
    category=migration_error_category(exc)
    return {"category":category,"retry_after_review":category=="sqlite_locked","message":migration_failure(exc)}

def migration_name_inventory(names):
    import re
    from itertools import islice
    if isinstance(names,(str,bytes)):raise ValueError("Expected migration names")
    rows=tuple(islice(names,10001))
    if len(rows)>10000 or any(not isinstance(n,str) or not re.fullmatch(r"[A-Za-z0-9_.-]{1,255}",n) for n in rows) or len(set(rows))!=len(rows):raise ValueError("Invalid migration names")
    return rows

def migration_execution_summary(applied):
    rows=migration_name_inventory(applied)
    return {"applied":rows,"count":len(rows),"status":"applied" if rows else "up_to_date"}

def migration_pending_summary(expected,applied):
    expected=migration_name_inventory(expected);applied=migration_name_inventory(applied)
    return {"pending":tuple(n for n in expected if n not in applied),"unexpected":tuple(n for n in applied if n not in expected)}

def migration_require_current(expected,applied):
    report=migration_pending_summary(expected,applied)
    if any(report.values()):raise RuntimeError("Migration inventory mismatch")
    return report

def migration_execution_json(applied):
    import json
    return json.dumps(migration_execution_summary(applied),separators=(",",":"))

def migration_failure_json(exc):
    import json
    return json.dumps(migration_error_report(exc),separators=(",",":"))

def migration_exit_status(*,applied=(),error=None):
    if error is not None:return {"exit_code":1,"error":migration_error_report(error)}
    return {"exit_code":0,**migration_execution_summary(applied)}

def migration_console_output(*,applied=(),error=None,as_json=False):
    import json
    result=migration_exit_status(applied=applied,error=error)
    if as_json:return json.dumps(result,separators=(",",":"))
    return result["error"]["message"] if error is not None else migration_success(result["applied"])
