from types import SimpleNamespace
import pytest
from sqlalchemy import select
from sqlalchemy.orm import DeclarativeBase,Mapped,mapped_column
from pyweb.orm_query_locking_read import lock_statement,lock_rows

class Base(DeclarativeBase):pass
class Item(Base):
    __tablename__="lock_fetch_guard"
    id:Mapped[int]=mapped_column(primary_key=True)

def test_fetch_window_guard():
    session=SimpleNamespace(in_transaction=lambda:True,get_bind=lambda:SimpleNamespace(dialect=SimpleNamespace(name="postgresql")))
    q=SimpleNamespace(model=Item,session=session,_select=lambda:select(Item).fetch(1))
    for fn in (lock_statement,lock_rows):
        with pytest.raises(ValueError,match="FETCH"):fn(q,max_rows=10)
    q._select=lambda:select(Item).limit(2)
    assert lock_statement(q,max_rows=10)._limit_clause.value==2
