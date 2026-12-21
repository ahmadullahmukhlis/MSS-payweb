import pytest
from sqlalchemy import create_engine,text
from sqlalchemy.orm import Session
from pyweb import database_health as h
@pytest.fixture
def engine():
    e=create_engine("sqlite://")
    with e.begin() as c: c.execute(text("create table things (id integer, name text)"))
    yield e
    e.dispose()
def test_pending(engine):
    with Session(engine) as s: assert h.session_pending_total(s)==0
def test_usable(engine):
    with Session(engine) as s: assert h.session_usable(s)
def test_state(engine):
    with Session(engine) as s: assert h.session_readiness(s)=={"usable":True,"clean":True,"transaction":False,"nested":False}
def test_idle(engine):
    with Session(engine) as s:
        assert h.require_idle_session(s) is s
        with s.begin():
            with pytest.raises(RuntimeError): h.require_idle_session(s)
def test_tables(engine): assert h.database_tables(engine)==("things",)
def test_missing(engine): assert h.missing_tables(engine,["things","users"])==("users",)
def test_columns(engine): assert h.database_columns(engine,"things")==("id","name")
def test_schema(engine): assert h.database_schema_report(engine,{"things":["id","age"],"users":["id"]})=={"ready":False,"missing":{"things":("age",),"users":None}}
def test_pool(engine): assert h.database_pool_budget(engine)["ready"] is None
def test_inventory(engine): assert h.database_readiness_inventory({"main":engine})["main"]["ready"]
