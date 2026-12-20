import pytest
from pyweb.database import Database
from pyweb.queue import Queue,Job
from pyweb.queue_terminal_payload_retention import redact
@pytest.fixture
def q():
    d=Database('sqlite://');Job.__table__.create(d.engine)
    with d.transaction() as s:
        for n,state,t,g in [('a','done',1,None),('b','cancelled',2,None),('a','pending',1,None),('a','done',20,None),('a','done',1,'group')]:
            s.add(Job(name=n,state=state,available=t,payload='{}',error='private',group_id=g))
    yield Queue(d)
    d.engine.dispose()
def read(q,i):
    with q.db.transaction() as s:
        j=s.get(Job,i);return j.payload,j.error

def test_dry_run(q):
    assert redact(q,before=10)=={'selected':[1,2],'redacted':0} and read(q,1)==('{}','private')

def test_confirmed(q):
    assert redact(q,before=10,confirmed=True)['redacted']==2 and read(q,1)==('null',None)

def test_pending(q):
    redact(q,before=10,confirmed=True);assert read(q,3)==('{}','private')

def test_cutoff(q):
    redact(q,before=20,confirmed=True);assert read(q,4)==('{}','private')

def test_group(q):
    redact(q,before=10,confirmed=True);assert read(q,5)==('{}','private')

def test_handler_scope(q):
    assert redact(q,before=10,names=['b'],confirmed=True)['selected']==[2] and read(q,1)==('{}','private')

def test_limit(q):
    assert redact(q,before=10,limit=1)['selected']==[1]

def test_idempotent(q):
    redact(q,before=10,confirmed=True);assert redact(q,before=10,confirmed=True)=={'selected':[],'redacted':0}

def test_invalid_confirm(q):
    with pytest.raises(ValueError):redact(q,before=10,confirmed=1)

def test_invalid_names(q):
    with pytest.raises(ValueError):redact(q,before=10,names='a')
