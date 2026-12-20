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
