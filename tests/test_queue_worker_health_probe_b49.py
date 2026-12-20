import pytest
from pyweb.database import Database
from pyweb.queue import Queue,Job
from pyweb.queue_worker_health_probe import lease_health
@pytest.fixture
def queue():
    d=Database('sqlite://');Job.__table__.create(d.engine);q=Queue(d)
    with d.transaction() as s:
        for name,state,lease in [('a','running',99),('a','running',100),('b','running',None),('b','running',101),('a','pending',None)]:
            s.add(Job(name=name,payload='{}',state=state,available=1,lease_until=lease))
    yield q
    d.engine.dispose()
def run(q,**kw):return lease_health(q,clock=lambda:100,**kw)

def test_expired(queue):
    assert run(queue)['expired']==2

def test_missing(queue):
    assert run(queue)['missing']==1

def test_unhealthy(queue):
    assert not run(queue)['healthy']

def test_threshold(queue):
    assert run(queue,max_expired=3)['healthy']

def test_filtered(queue):
    assert run(queue,names=['a'])=={'healthy':False,'expired':2,'missing':0}

def test_empty_match(queue):
    assert run(queue,names=['c'])=={'healthy':True,'expired':0,'missing':0}

def test_invalid_clock(queue):
    with pytest.raises(ValueError):lease_health(queue,clock=lambda:float('nan'))

def test_bad_threshold(queue):
    with pytest.raises(ValueError):run(queue,max_expired=True)

def test_duplicate_names(queue):
    with pytest.raises(ValueError):run(queue,names=['a','a'])

def test_scalar(queue):
    with pytest.raises(ValueError):run(queue,names='a')
