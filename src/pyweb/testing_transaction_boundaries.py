from contextlib import contextmanager
from sqlalchemy.orm import Session

@contextmanager
def isolated_session(db):
    with db.engine.connect() as connection:
        outer=connection.begin()
        try:
            with Session(bind=connection,join_transaction_mode="create_savepoint",expire_on_commit=False) as session:
                yield session
        finally:
            if outer.is_active:outer.rollback()

def assert_no_changes(db,model,operation):
    from sqlalchemy import select,func
    with db.transaction() as s:before=s.scalar(select(func.count()).select_from(model))
    operation()
    with db.transaction() as s:after=s.scalar(select(func.count()).select_from(model))
    assert before==after,f"Row count changed: {before} to {after}"
