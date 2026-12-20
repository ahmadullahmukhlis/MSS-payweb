import pytest
from pyweb.database import Database
from pyweb.queue import Queue,Job
from pyweb.horizon_job_backlog import backlog_summary
@pytest.fixture
def queue():
    d=Database('sqlite://');Job.__table__.create(d.engine)
    q=Queue(d)
    for name in ('a','b','c'): q.register(name,lambda _:None)
    with d.transaction() as s:
        for name,state,available in [('a','pending',10),('a','pending',100),('b','pending',15),('b','running',0),('a','failed',0),('a','waiting',0),('b','done',0)]:
            s.add(Job(name=name,state=state,available=available,payload='null'))
    yield q
    d.engine.dispose()
def run(q,names=('a','b'),**kw):
    opts=dict(now=20);opts.update(kw)
    return backlog_summary(q,1,names,lambda *a:True,**opts)

def test_pending_total(queue):
    assert run(queue)['totals']['pending']==3

def test_due_total(queue):
    assert run(queue)['totals']['due']==2

def test_failed_total(queue):
    assert run(queue)['totals']['failed']==1

def test_running_total(queue):
    assert run(queue)['totals']['running']==1

def test_waiting_total(queue):
    assert run(queue)['totals']['waiting']==1

def test_oldest(queue):
    assert run(queue)['oldest_due_seconds']==10

def test_age_filter(queue):
    assert run(queue,min_due_age=8)['delayed_handlers']==['a']

def test_empty_handler(queue):
    assert run(queue,names=['c'])['oldest_due_seconds'] is None

def test_authorization(queue):
    with pytest.raises(PermissionError): backlog_summary(queue,1,['a'],lambda *a:False,now=20)

def test_invalid_age(queue):
    with pytest.raises(ValueError): run(queue,min_due_age=-1)
