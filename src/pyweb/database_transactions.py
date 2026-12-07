from contextlib import contextmanager
from sqlalchemy import text
from sqlalchemy.exc import DBAPIError
from .orm_tools import savepoint
def transaction(db):return db.transaction()
def nested(session):return savepoint(session)
def flush(session):session.flush()
def rollback(session):session.rollback()
def is_active(session):return session.is_active
def in_transaction(session):return session.in_transaction()
def connection_dialect(session):return session.get_bind().dialect.name
def isolation_level(session):return session.connection().get_isolation_level()
def execute_scalar(session,statement,parameters=None):return session.execute(statement,parameters or {}).scalar_one()
def execute_rows(session,statement,parameters=None):return [dict(row) for row in session.execute(statement,parameters or {}).mappings()]
def serialization_failure(error):
    orig=getattr(error,"orig",error)
    return getattr(orig,"sqlstate",getattr(orig,"pgcode",None)) in ("40001","40P01")
def retry_transaction(db,callback,attempts=3):
    if type(attempts) is not int or not 1<=attempts<=5:raise ValueError("Invalid attempts")
    for attempt in range(attempts):
        try:
            with db.transaction() as session:return callback(session)
        except DBAPIError as error:
            if attempt+1==attempts or not serialization_failure(error):raise
