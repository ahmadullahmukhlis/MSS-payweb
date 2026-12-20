import pytest
from pyweb.database import Database
from pyweb.queue import Queue,Job
from pyweb.queue_pending_reschedule import reschedule
@pytest.fixture
def queue():
    d=Database('sqlite://');Job.__table__.create(d.engine)
    q=Queue(d)
    with d.transaction() as s:
        s.add_all([Job(id=1,name='a',payload='null',available=10,state='pending'),Job(id=2,name='a',payload='null',available=10,state='running'),Job(id=3,name='a',payload='null',available=10,state='pending',group_id='group')])
    yield q
    d.engine.dispose()
def run(queue,id=1,available=20,**kw):
    opts=dict(actor='admin',authorize=lambda *a:True);opts.update(kw)
    return reschedule(queue,id,available,**opts)
def when(q,id=1):
    with q.db.transaction() as s: return s.get(Job,id).available

def test_matching_precondition(queue):
    assert run(queue,expected_available=10) and when(queue)==20

def test_stale_precondition(queue):
    assert not run(queue,expected_available=9) and when(queue)==10

def test_optional_precondition(queue):
    assert run(queue) and when(queue)==20

def test_denied(queue):
    assert not run(queue,authorize=lambda *a:False) and when(queue)==10

def test_truthy_denied(queue):
    assert not run(queue,authorize=lambda *a:1)

def test_missing(queue):
    assert not run(queue,id=999)

def test_running(queue):
    assert not run(queue,id=2) and when(queue,2)==10

def test_grouped(queue):
    assert not run(queue,id=3) and when(queue,3)==10

def test_invalid_timestamp(queue):
    with pytest.raises(ValueError): run(queue,available=-1)

def test_invalid_precondition(queue):
    with pytest.raises(ValueError): run(queue,expected_available=True)
