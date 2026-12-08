from alembic.runtime.migration import MigrationContext

def revision_status(db,expected):
    expected=frozenset(expected)
    if not expected or any(not isinstance(v,str) or not v for v in expected):raise ValueError("Expected revision identifiers")
    with db.engine.connect() as connection:
        actual=frozenset(MigrationContext.configure(connection).get_current_heads())
    return {"ready":actual==expected,"missing":sorted(expected-actual),"unexpected":sorted(actual-expected)}

def require_revisions(db,expected):
    status=revision_status(db,expected)
    if not status["ready"]:raise RuntimeError("Database migration revisions do not match deployment")
    return status
