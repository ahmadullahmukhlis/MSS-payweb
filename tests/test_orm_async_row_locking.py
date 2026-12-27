import pytest
from sqlalchemy import Integer
from sqlalchemy.orm import Mapped,mapped_column
from sqlalchemy.dialects import postgresql
from unittest.mock import Mock
from pyweb.database import Model
from pyweb.orm_async_query import AsyncQuery

class AsyncLockRecord(Model):
    __tablename__="orm_async_lock_record"
    id:Mapped[int]=mapped_column(Integer,primary_key=True)

def test_async_row_lock_contract():
    session=Mock()
    session.in_transaction.return_value=True
    session.sync_session.get_bind.return_value.dialect.name="postgresql"
    q=AsyncQuery(AsyncLockRecord,session).where_key(1)
    sql=lambda query:str(query.statement.compile(dialect=postgresql.dialect()))
    assert "FOR UPDATE SKIP LOCKED" in sql(q.lock_for_update(skip_locked=True))
    assert "FOR SHARE NOWAIT" in sql(q.shared_lock(nowait=True))
    assert "WHERE" in sql(q.lock_for_update())
    assert "FOR UPDATE" not in sql(q)
    with pytest.raises(ValueError):q.shared_lock(nowait=1)
    session.in_transaction.return_value=False
    with pytest.raises(RuntimeError):q.lock_for_update()
    session.in_transaction.return_value=True
    session.sync_session.get_bind.return_value.dialect.name="sqlite"
    with pytest.raises(NotImplementedError):q.shared_lock()
