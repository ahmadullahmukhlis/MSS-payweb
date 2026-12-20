import pytest
from itertools import repeat
from pyweb.database import Database
from pyweb.queue import Queue,Job
from pyweb.queue_job_state_counts_by_handler import handler_counts
@pytest.fixture
def q():
    d=Database('sqlite://');Job.__table__.create(d.engine)
    with d.transaction() as s:
        for n,state in [('a','pending'),('a','pending'),('a','done'),('b','running')]:s.add(Job(name=n,state=state,available=1,payload='null'))
    yield Queue(d)
    d.engine.dispose()
def run(q,**kw):return handler_counts(q,names=['a','b','c'],**kw)

def test_default(q):
    assert run(q)=={'a':{'pending':2,'done':1},'b':{'running':1},'c':{}}

def test_state_filter(q):
    assert run(q,states=['done'])=={'a':{'done':1},'b':{},'c':{}}

def test_zero_fill(q):
    assert run(q,states=['done'],include_zero=True)['b']=={'done':0}

def test_zero_existing(q):
    assert run(q,states=['pending','done'],include_zero=True)['a']=={'pending':2,'done':1}

def test_dedupe(q):
    assert list(handler_counts(q,names=['a','a']))==['a']

def test_order(q):
    assert list(handler_counts(q,names=['b','a']))==['b','a']

def test_no_states(q):
    with pytest.raises(ValueError):run(q,include_zero=True)

def test_scalar(q):
    with pytest.raises(ValueError):handler_counts(q,names='a')

def test_infinite(q):
    with pytest.raises(ValueError):handler_counts(q,names=repeat('a'))

def test_invalid_state(q):
    with pytest.raises(ValueError):run(q,states=[True])
