from pyweb.orm_query_locking_read import *
from sqlalchemy import select,Integer
from sqlalchemy.orm import DeclarativeBase,Mapped,mapped_column
from sqlalchemy.dialects import postgresql
from types import SimpleNamespace
import pytest
class Base(DeclarativeBase): pass
class Item(Base):
    __tablename__="items"
    id:Mapped[int]=mapped_column(Integer,primary_key=True)
class Result:
    def unique(self): return [1]
    def close(self): self.closed=True
class Session:
    def in_transaction(self): return True
    def get_bind(self): return SimpleNamespace(dialect=postgresql.dialect())
    def scalars(self,statement): return Result()
class Query:
    model=Item
    session=Session()
    def _select(self): return select(Item)
def sql(statement): return str(statement.compile(dialect=postgresql.dialect()))

def test_lock_mode():
    assert lock_mode(nowait=True)["nowait"]

def test_require_lock_context():
    assert require_lock_context(Query()) is Query.session

def test_lock_statement():
    assert "FOR UPDATE" in sql(lock_statement(Query()))

def test_lock_exclusive():
    assert lock_exclusive(Query())==[1]

def test_lock_shared():
    assert lock_shared(Query())==[1]

def test_lock_nowait():
    assert lock_nowait(Query())==[1]

def test_lock_skip_locked():
    assert lock_skip_locked(Query())==[1]

def test_lock_first():
    assert lock_first(Query())==1

def test_lock_require_one():
    assert lock_require_one(Query())==1

def test_lock_authorized():
    assert lock_authorized(Query(),actor="u",authorize=lambda *a:True)==[1]
