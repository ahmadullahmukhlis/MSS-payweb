from contextlib import contextmanager
from sqlalchemy.orm import Session

@contextmanager
def isolated_transaction(db,level):
    if level not in {"READ COMMITTED","REPEATABLE READ","SERIALIZABLE","READ UNCOMMITTED"}:raise ValueError("Unsupported isolation level")
    with db.engine.connect().execution_options(isolation_level=level) as connection:
        with Session(bind=connection,expire_on_commit=False) as session:
            with session.begin():yield session
