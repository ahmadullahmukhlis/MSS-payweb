import pytest
from itertools import repeat
from pyweb.database import Database
from pyweb.queue import Queue,Job
from pyweb.queue_job_payload_inspection import inspect_job
@pytest.fixture
def data():
    db=Database('sqlite://');Job.__table__.create(db.engine);q=Queue(db);q.register('x',lambda p:None)
    a=q.dispatch('x',{'public':1,'secret':'synthetic'})
    b=q.dispatch('x',[1,2])
    yield q,a,b;db.engine.dispose()
def run(data,**kw):return inspect_job(data[0],data[1],actor='admin',authorize=lambda *a:True,**kw)

def test_contract_1(data):
    assert 'payload' not in run(data)

def test_contract_2(data):
    assert run(data,include_payload=True)['payload']=={'public':1,'secret':'synthetic'}

def test_contract_3(data):
    assert run(data,include_payload=True,fields=['public'])['payload']=={'public':1}

def test_contract_4(data):
    assert run(data,include_payload=True,fields=['missing'])['payload']=={}

def test_contract_5(data):
    assert run(data,include_payload=True,fields=[])['payload']=={}

def test_contract_6(data):
    with pytest.raises(ValueError):run(data,include_payload=True,max_payload_bytes=1)

def test_contract_7(data):
    assert 'payload' not in run(data,max_payload_bytes=1)

def test_contract_8(data):
    with pytest.raises(ValueError):run(data,fields=['public'])

def test_contract_9(data):
    with pytest.raises(ValueError):run(data,include_payload=True,fields=repeat('public'))

def test_contract_10(data):
    assert inspect_job(data[0],data[1],actor='guest',authorize=lambda *a:False,include_payload=True) is None
