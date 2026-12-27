import pytest
from sqlalchemy import Integer,create_engine
from sqlalchemy.orm import Mapped,mapped_column,Session
from sqlalchemy.dialects import postgresql
from unittest.mock import Mock
from pyweb.database import Model

class LockRecord(Model):
    __tablename__="orm_sync_lock_record"
    id:Mapped[int]=mapped_column(Integer,primary_key=True)

def test_row_lock_contract():
    session=Mock()
    session.in_transaction.return_value=True
    session.get_bind.return_value.dialect.name="postgresql"
    q=LockRecord.query(session).where_key(1)
    sql=lambda query:str(query.statement.compile(dialect=postgresql.dialect()))
    assert "FOR UPDATE NOWAIT" in sql(q.lock_for_update(nowait=True))
    assert "FOR SHARE SKIP LOCKED" in sql(q.shared_lock(skip_locked=True))
    assert "WHERE" in sql(q.lock_for_update())
    assert "FOR UPDATE" not in sql(q)
    with pytest.raises(ValueError):q.lock_for_update(nowait=True,skip_locked=True)
    session.in_transaction.return_value=False
    with pytest.raises(RuntimeError):q.shared_lock()
    engine=create_engine("sqlite://")
    try:
        with Session(engine) as s,s.begin():
            with pytest.raises(NotImplementedError):LockRecord.query(s).lock_for_update()
    finally:engine.dispose()
