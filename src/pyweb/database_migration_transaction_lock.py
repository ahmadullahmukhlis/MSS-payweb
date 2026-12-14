from sqlalchemy import text
from contextlib import contextmanager
@contextmanager
def migration_lock(db,identity):
    if type(identity) is not int or not -(2**63)<=identity<2**63:raise ValueError("Invalid lock identity")
    if db.engine.dialect.name!="postgresql":raise ValueError("PostgreSQL required")
    with db.transaction() as s:
        acquired=s.scalar(text("SELECT pg_try_advisory_xact_lock(:key)"),{"key":identity})
        if acquired is not True:raise RuntimeError("Migration lock unavailable")
        yield s
