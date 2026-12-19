from alembic.runtime.migration import MigrationContext
from itertools import islice
import re

def revision_status(db,expected):
    if isinstance(expected,str): raise ValueError("Expected revision inventory")
    rows=list(islice(expected,101))
    if not 1<=len(rows)<=100 or any(not isinstance(v,str) or not re.fullmatch(r"[A-Za-z0-9_.-]{1,128}",v) for v in rows) or len(set(rows))!=len(rows):
        raise ValueError("Expected unique revision identifiers")
    wanted=frozenset(rows)
    with db.engine.connect() as connection:
        actual=frozenset(MigrationContext.configure(connection).get_current_heads())
    return {"ready":actual==wanted,"missing":sorted(wanted-actual),"unexpected":sorted(actual-wanted)}

def require_revisions(db,expected):
    status=revision_status(db,expected)
    if not status["ready"]: raise RuntimeError("Database migration revisions do not match deployment")
    return status
