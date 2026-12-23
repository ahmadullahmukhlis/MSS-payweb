import pytest
from sqlalchemy import create_engine,text
from sqlalchemy.orm import Session
from pyweb import transaction_savepoints as m
@pytest.fixture
def session():
    e=create_engine("sqlite://")
    with Session(e) as s:
        with s.begin():
            s.execute(text("create table example (id integer primary key)"))
            yield s
    e.dispose()

from sqlalchemy import select

def test_require_outer_transaction(session):
    assert m.require_outer_transaction(session) is session

def test_savepoint_exceptions(session):
    with pytest.raises(ValueError): m.savepoint_exceptions((BaseException,))

def test_savepoint_call(session):
    assert m.savepoint_call(session,lambda s:42)==(True,42)

def test_savepoint_require(session):
    assert m.savepoint_require(session,lambda s:3)==3

def test_savepoint_plan(session):
    with pytest.raises(ValueError): m.savepoint_plan([('x',lambda s:0,['missing'])])

def test_savepoint_workflow(session):
    r=m.savepoint_workflow(session,[('a',lambda s:s.execute(text('insert into example values (1)')),[]),('b',lambda s:s.execute(text('insert into example values (1)')),['a']),('c',lambda s:9,['b'])])
    assert [v['status'] for v in r.values()]==['ok','failed','skipped']

def test_savepoint_atomic_group(session):
    ok,v=m.savepoint_atomic_group(session,[lambda s:s.execute(text('insert into example values (1)')),lambda s:s.execute(text('insert into example values (1)'))])
    assert not ok and session.scalar(text('select count(*) from example'))==0

def test_savepoint_success_values(session):
    assert m.savepoint_success_values({'a':{'status':'ok','value':2},'b':{'status':'failed','value':None}})=={'a':2}

def test_savepoint_failure_names(session):
    assert m.savepoint_failure_names({'a':{'status':'failed'},'b':{'status':'skipped'}})==('a',)

def test_savepoint_require_success(session):
    with pytest.raises(RuntimeError): m.savepoint_require_success({'a':{'status':'skipped'}})
