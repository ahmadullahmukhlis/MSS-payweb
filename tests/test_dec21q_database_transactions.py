import pytest
from contextlib import contextmanager
from sqlalchemy import create_engine,text
from sqlalchemy.orm import Session
from pyweb import database_transactions as d
@pytest.fixture
def session():
    engine=create_engine("sqlite://")
    with Session(engine) as s:
        yield s
    engine.dispose()
Q=text("select 1 as id union all select 2")
def test_one(session): assert d.execute_one_row(session,text("select 1 as id"))=={"id":1}
def test_optional(session): assert d.execute_optional_row(session,text("select 1 where 0")) is None
def test_unique(session): assert d.execute_unique_rows(session,text("select 1 as id union all select 1"))==[{"id":1}]
def test_exact(session):
    assert len(d.execute_exact_rows(session,Q,2))==2
    with pytest.raises(ValueError): d.execute_exact_rows(session,Q,1)
def test_scalars(session):
    assert d.execute_limited_scalars(session,Q,2)==[1,2]
    with pytest.raises(ValueError): d.execute_limited_scalars(session,Q,1)
def test_keyed(session): assert d.execute_keyed_rows(session,Q,"id")=={1:{"id":1},2:{"id":2}}
def test_affected(session):
    with session.begin():
        session.execute(text("create table sample (id integer)"))
        with pytest.raises(ValueError): d.execute_affected_rows(session,text("insert into sample values (1)"),expected=2)
        assert session.execute(text("select count(*) from sample")).scalar_one()==0
        assert d.execute_affected_rows(session,text("insert into sample values (1)"),expected=1)==1
def test_state(session): assert d.transaction_state(session)=={"active":True,"transaction":False,"nested":False}
def test_nested(session):
    with session.begin():
        with pytest.raises(RuntimeError): d.require_nested_transaction(session)
        with session.begin_nested(): assert d.require_nested_transaction(session) is session
def test_steps(session):
    class DB:
        @contextmanager
        def transaction(self):
            with session.begin(): yield session
    assert d.run_transaction_steps(DB(),[lambda s:s.execute(text("select 1")).scalar_one(),lambda s:2])==(1,2)
