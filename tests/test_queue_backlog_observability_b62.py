import pytest
from pyweb.database import Database
from pyweb.queue import Job,Queue
from pyweb.queue_backlog_observability import snapshot
@pytest.fixture
def q():
    db=Database('sqlite://');Job.__table__.create(db.engine)
    with db.transaction() as s:
        for n,state,t,lease in [('a','pending',80,None),('a','pending',120,None),('b','pending',100,None),('a','running',70,100),('b','running',70,101)]:
            s.add(Job(name=n,payload='null',state=state,available=t,lease_until=lease))
    yield Queue(db);db.engine.dispose()
def run(q,**kw):return snapshot(q,clock=lambda:100,**kw)

def test_contract_1(q):
    assert run(q)['counts']=={'pending':3,'running':2}

def test_contract_2(q):
    assert run(q)['oldest_ready_age_seconds']==20

def test_contract_3(q):
    assert run(q)['expired_leases']==1

def test_contract_4(q):
    assert run(q,name='b')['oldest_ready_age_seconds']==0

def test_contract_5(q):
    assert run(q,name='b')['expired_leases']==0

def test_contract_6(q):
    assert run(q,include_ready=True)['ready']==2

def test_contract_7(q):
    assert run(q,name='a',include_ready=True)['delayed']==1

def test_contract_8(q):
    assert run(q,name='missing',include_ready=True)=={'counts':{},'oldest_ready_age_seconds':None,'expired_leases':0,'ready':0,'delayed':0}

def test_contract_9(q):
    with pytest.raises(ValueError):run(q,include_ready=1)

def test_contract_10(q):
    with pytest.raises(ValueError):snapshot(q,clock=lambda:float('inf'))
