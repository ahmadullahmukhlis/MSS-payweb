import pytest
from contextlib import contextmanager
from types import SimpleNamespace as N
from sqlalchemy import select,literal,text
from pyweb import database_transaction_readonly as r
class Result:
    def scalar_one(self): return "on"
    def mappings(self): return self
    def all(self): return [{"x":1}]
class Session:
    def execute(self,*args): return Result()
    def get_bind(self): return N(dialect=N(name="postgresql"))
    def in_transaction(self): return True
class DB:
    engine=N(dialect=N(name="postgresql"))
    @contextmanager
    def transaction(self): yield Session()
S=select(literal(1).label("x"))
def test_supported(): assert r.readonly_supported(DB())
def test_status(): assert r.readonly_status(Session())
def test_require():
    s=Session();assert r.readonly_require(s) is s
def test_run(): assert r.readonly_run(DB(),lambda s:1)==1
def test_select():
    with pytest.raises(TypeError): r.readonly_select(text("DELETE FROM t"))
def test_rows(): assert r.readonly_rows(DB(),S)==[{"x":1}]
def test_scalar(): assert r.readonly_scalar(DB(),S)==1
def test_exists(): assert r.readonly_exists(DB(),S)
def test_dependency():
    g=r.readonly_dependency(DB())();assert isinstance(next(g),Session);g.close()
def test_health(): assert r.readonly_health(DB())=={"supported":True,"ready":True}
