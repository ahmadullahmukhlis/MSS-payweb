import pytest
from pyweb.database import Database
from pyweb.queue import Queue,Job
from pyweb.queue_authorized_failed_job_retry import retry_failed
@pytest.fixture
def data():
    db=Database('sqlite://');Job.__table__.create(db.engine)
    with db.transaction() as s:
        i=Job.create(s,name='x',payload='null',state='failed',available=0,attempts=3,error='Error').id
        g=Job.create(s,name='x',payload='null',state='failed',available=0,group_id='a'*32).id
    yield Queue(db),i,g
    db.engine.dispose()
def run(data,**kw):return retry_failed(data[0],data[1],'admin',lambda a,r:True,**kw)

def test_contract_1(data):
    assert run(data,clock=lambda:100)

def test_contract_2(data):
    assert run(data,clock=lambda:100,delay=5)
    with data[0].db.transaction() as s:
        row=s.get(Job,data[1]);assert (row.state,row.attempts,row.error,row.available)==('pending',0,None,105)

def test_contract_3(data):
    assert run(data) and not run(data)

def test_contract_4(data):
    assert not retry_failed(data[0],data[2],'admin',lambda *a:True)

def test_contract_5(data):
    assert not retry_failed(data[0],999,'admin',lambda *a:True)

def test_contract_6(data):
    assert not retry_failed(data[0],data[1],'guest',lambda *a:False)

def test_contract_7(data):
    assert not retry_failed(data[0],data[1],'guest',lambda *a:1)

def test_contract_8(data):
    with pytest.raises(ValueError):run(data,delay=True)

def test_contract_9(data):
    with pytest.raises(ValueError):run(data,clock=lambda:float('nan'))

def test_contract_10(data):
    with pytest.raises(ValueError):retry_failed(data[0],True,'admin',lambda *a:True)
