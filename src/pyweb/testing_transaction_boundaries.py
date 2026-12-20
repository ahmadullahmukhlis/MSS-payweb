from contextlib import contextmanager
from sqlalchemy.orm import Session

@contextmanager
def isolated_session(db):
    with db.engine.connect() as connection:
        outer=connection.begin()
        try:
            # SQLite legacy transaction control does not emit BEGIN before SAVEPOINT.
            if connection.dialect.name=="sqlite":
                driver=connection.connection.driver_connection
                if not driver.in_transaction:connection.exec_driver_sql("BEGIN")
            with Session(bind=connection,join_transaction_mode="create_savepoint",expire_on_commit=False) as session:
                yield session
        finally:
            if outer.is_active:outer.rollback()

def assert_no_changes(db,model,operation,*,check_on_error=False):
    from sqlalchemy import select,func
    if not callable(operation) or type(check_on_error) is not bool:raise ValueError("Invalid operation policy")
    def count():
        with db.transaction() as s:return s.scalar(select(func.count()).select_from(model))
    before=count()
    def verify():
        after=count()
        assert before==after,f"Row count changed: {before} to {after}"
    try:operation()
    except Exception:
        if check_on_error:verify()
        raise
    else:verify()
