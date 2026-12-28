import pytest
from sqlalchemy import Table,Column,Integer,MetaData,select
from sqlalchemy.dialects import postgresql
from types import SimpleNamespace as N
from pyweb import orm_query_locking_read as m
T=Table("items",MetaData(),Column("id",Integer,primary_key=True))
class Session:
    is_active=True
    def in_transaction(self):return True
    def get_bind(self):return N(dialect=N(name="postgresql"))
    def scalars(self,statement):
        self.sql=str(statement.compile(dialect=postgresql.dialect()))
        return N(unique=lambda:iter([1,2]),close=lambda:None)
def query(s=None,statement=None):
    return N(model=T,session=s or Session(),_select=lambda:select(T) if statement is None else statement)

def test_postgres_key_share_modes():
    q=query();m.lock_key_share(q,nowait=True)
    assert "FOR KEY SHARE" in q.session.sql and "NOWAIT" in q.session.sql
    m.lock_no_key_update(q,skip_locked=True)
    assert "FOR NO KEY UPDATE" in q.session.sql and "SKIP LOCKED" in q.session.sql

def test_existing_lock_not_replaced():
    with pytest.raises(ValueError):m.lock_statement(query(statement=select(T).with_for_update()))

def test_failed_transaction_rejected():
    s=Session();s.is_active=False
    with pytest.raises(RuntimeError):m.lock_rows(query(s))

def test_invalid_key_share_policy():
    with pytest.raises(ValueError):m.lock_mode(key_share=1)

def test_row_authorization_denial():
    q=query()
    with pytest.raises(PermissionError):m.lock_authorized_rows(q,actor=1,authorize=lambda a,r:r==1)
    assert m.lock_authorized_rows(q,actor=1,authorize=lambda *_:True)==[1,2]
