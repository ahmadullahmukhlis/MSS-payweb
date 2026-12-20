import pytest
from pyweb.database import Database
from pyweb.queue import Queue,Job
from pyweb.queue_pending_handler_age import pending_age
@pytest.fixture
def q():
    d=Database('sqlite://');Job.__table__.create(d.engine)
    with d.transaction() as s:
        for n,state,t in [('a','pending',10),('a','pending',15),('b','pending',17),('b','pending',30),('c','running',0)]:s.add(Job(name=n,state=state,available=t,payload='null'))
    yield Queue(d)
    d.engine.dispose()
def run(q,**kw):return pending_age(q,now=20,**kw)

def test_oldest(q):
    assert run(q)[0]['age_seconds']==10

def test_count(q):
    assert run(q)[0]['ready_count']==2

def test_future_excluded(q):
    assert run(q)[1]['ready_count']==1

def test_state_excluded(q):
    assert [x['name'] for x in run(q)]==['a','b']

def test_minimum(q):
    assert [x['name'] for x in run(q,minimum_age=5)]==['a']

def test_inclusive(q):
    assert len(run(q,minimum_age=10))==1

def test_filter(q):
    assert run(q,names=['b'])[0]['name']=='b'

def test_limit(q):
    assert len(run(q,limit=1))==1

def test_invalid_time(q):
    with pytest.raises(ValueError):pending_age(q,now=True)

def test_invalid_names(q):
    with pytest.raises(ValueError):run(q,names=['a','a'])
