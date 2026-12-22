from pyweb import database_transaction_savepoint_batch as m
from sqlalchemy import create_engine,text
from sqlalchemy.orm import Session
import pytest
rows=[{'index':0,'accepted':True},{'index':1,'accepted':False}]
@pytest.fixture
def s():
    engine=create_engine('sqlite://')
    try:
        with engine.begin() as c: c.execute(text('create table items(id integer primary key)'))
        with Session(engine) as session:
            with session.begin(): yield session
    finally: engine.dispose()
def insert(s,v): s.execute(text('insert into items values(:id)'),{'id':v})

def test_batch_validate_rejection_budget(s):
    assert m.batch_validate_rejection_budget(1)==1

def test_batch_rejection_budget_report(s):
    assert m.batch_rejection_budget_report(rows,1)['within_budget']

def test_batch_require_rejection_budget(s):
    assert m.batch_require_rejection_budget(rows,1)==rows

def test_process_budgeted_batch(s):
    assert len(m.process_budgeted_batch(s,[1,1],insert,maximum_rejections=1))==2

def test_batch_result_transition(s):
    assert m.batch_result_transition(rows,[{'index':0,'accepted':True},{'index':1,'accepted':True}])['recovered']==(1,)

def test_batch_retry_budget(s):
    assert m.batch_retry_budget([1,2],rows,maximum=1)==((1,2),)

def test_batch_retry_budgeted(s):
    assert m.batch_retry_budgeted(s,[1,2],rows,insert,maximum=1)['summary']['accepted']==2

def test_batch_result_digest(s):
    assert len(m.batch_result_digest(rows))==64

def test_batch_require_digest(s):
    assert len(m.batch_require_digest(rows,m.batch_result_digest(rows)))==2

def test_batch_retry_report_checked(s):
    assert m.batch_retry_report_checked(rows,[{'index':1,'accepted':True}])['transition']['remaining']==()

def test_budget_rollback(s):
    with pytest.raises(RuntimeError): m.process_budgeted_batch(s,[1,1],insert,maximum_rejections=0)
    assert s.scalar(text('select count(*) from items'))==0
