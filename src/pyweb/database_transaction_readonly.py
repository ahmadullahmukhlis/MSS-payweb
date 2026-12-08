from contextlib import contextmanager
from sqlalchemy import text

@contextmanager
def readonly_transaction(db):
    if db.engine.dialect.name!="postgresql":raise NotImplementedError("PostgreSQL required")
    with db.transaction() as session:
        session.execute(text("SET TRANSACTION READ ONLY"))
        yield session
