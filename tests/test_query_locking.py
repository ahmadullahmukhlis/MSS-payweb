import pytest
from sqlalchemy import select
from sqlalchemy.dialects import postgresql
from types import SimpleNamespace
from pyweb.query_locking import *
class Fake:
    def __init__(self,stmt=None):
        from sqlalchemy import table,column
        self.model=table("items",column("id"))
        self.statement=stmt if stmt is not None else select(self.model)
        self.session=SimpleNamespace(get_bind=lambda:SimpleNamespace(dialect=SimpleNamespace(name="postgresql")))
    def _new(self,stmt):return Fake(stmt)
    def first(self):return str(self.statement.compile(dialect=postgresql.dialect()))
    def get(self):return [self.first()]
    def limit(self,n):return self._new(self.statement.limit(n))
@pytest.mark.parametrize("fn,expected",[(for_update,"FOR UPDATE"),(nowait,"NOWAIT"),(skip_locked,"SKIP LOCKED"),(shared_lock,"FOR SHARE"),(shared_nowait,"NOWAIT"),(shared_skip_locked,"SKIP LOCKED"),(key_share,"FOR KEY SHARE"),(no_key_update,"FOR NO KEY UPDATE"),(lock_model,"OF items"),(lock_model_nowait,"NOWAIT")])
def test_compile(fn,expected):
    assert expected in fn(Fake()).first()
def test_first():assert "FOR UPDATE" in lock_first(Fake())
def test_many():assert "FOR UPDATE" in lock_many(Fake())[0]
