import pytest
from itertools import repeat
from pyweb.database import Database
from pyweb.queue import Job,Queue
from pyweb.queue_transactional_dispatch_batch import dispatch_batch
@pytest.fixture
def data():
    d=Database('sqlite://');Job.__table__.create(d.engine);q=Queue(d);q.register('x',lambda p:None)
    with d.transaction() as s:yield q,s
    d.engine.dispose()
def run(data,items,**kw):return dispatch_batch(data[0],items,session=data[1],**kw)
def empty(data):assert Job.query(data[1]).count()==0

def test_contract_1(data):
    assert len(run(data,[('x',{},0),('x',{},2)]))==2

def test_contract_2(data):
    assert run(data,[])==[]

def test_contract_3(data):
    assert len(run(data,[('x',{},0)],max_total_bytes=2))==1

def test_contract_4(data):
    with pytest.raises(ValueError):run(data,[('x',{},0),('x',{},0)],max_total_bytes=3)
    empty(data)

def test_contract_5(data):
    with pytest.raises(ValueError):run(data,[('x',{},0),('x',{},365*86400+1)])
    empty(data)

def test_contract_6(data):
    with pytest.raises(ValueError):run(data,[('x',{},0),('bad',{},0)])
    empty(data)

def test_contract_7(data):
    with pytest.raises(ValueError):run(data,repeat(('x',{},0)),max_jobs=2)
    empty(data)

def test_contract_8(data):
    with pytest.raises(ValueError):run(data,[('x',float('nan'),0)])
    empty(data)

def test_contract_9(data):
    with pytest.raises(ValueError):run(data,[('x','a'*65536,0)])
    empty(data)

def test_contract_10(data):
    with pytest.raises(ValueError):run(data,[],max_total_bytes=True)
