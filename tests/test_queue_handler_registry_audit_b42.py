import pytest
from pyweb.database import Database
from pyweb.queue import Queue,Job
from pyweb.queue_handler_registry_audit import audit_page,unregistered_jobs
@pytest.fixture
def queue():
    d=Database('sqlite://');Job.__table__.create(d.engine)
    q=Queue(d);q.register('known',lambda _:None)
    with d.transaction() as s:
        for name,state in [('a','pending'),('a','running'),('b','waiting'),('c','done'),('known','pending')]:
            s.add(Job(name=name,payload='null',available=1,state=state))
    yield q
    d.engine.dispose()

def test_legacy_api(queue):
    assert unregistered_jobs(queue)=={'a':2,'b':1}

def test_active_only(queue):
    assert 'c' not in audit_page(queue)['items']

def test_registered_excluded(queue):
    assert 'known' not in audit_page(queue)['items']

def test_page_limit(queue):
    assert audit_page(queue,limit=1)['items']=={'a':2}

def test_next_cursor(queue):
    assert audit_page(queue,limit=1)['next_cursor']=='a'

def test_resume(queue):
    assert audit_page(queue,after='a')=={'items':{'b':1},'next_cursor':None}

def test_state_filter(queue):
    assert audit_page(queue,states=['running'])['items']=={'a':1}

def test_empty_page(queue):
    assert audit_page(queue,after='z')['items']=={}

def test_invalid_state(queue):
    with pytest.raises(ValueError): audit_page(queue,states=['done'])

def test_invalid_limit(queue):
    with pytest.raises(ValueError): audit_page(queue,limit=0)
