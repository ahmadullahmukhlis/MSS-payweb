import pytest
from pyweb.database import Database
from pyweb.event_outbox_dispatch import EventOutbox,OutboxEvent
class Events:
    def __init__(self):self.calls=[]
    def dispatch(self,n,p):self.calls.append((n,p))
@pytest.fixture
def service():
    d=Database('sqlite://');OutboxEvent.__table__.create(d.engine);o=EventOutbox(d,Events())
    with d.transaction() as s:
        for n,p in [('a',1),('b',2),('a',3)]:o.enqueue(s,n,p)
    yield o;d.engine.dispose()

def test_contract_1(service):
    assert service.backlog()==3

def test_contract_2(service):
    assert service.backlog(name='a')==2

def test_contract_3(service):
    assert service.drain(name='a',limit=1)==1 and service.events.calls==[('a',1)]

def test_contract_4(service):
    assert service.drain(name='b')==1 and service.backlog()==2

def test_contract_5(service):
    assert service.drain()==3 and service.drain()==0

def test_contract_6(service):
    with pytest.raises(PermissionError):service.prune_delivered(through=3)

def test_contract_7(service):
    assert service.prune_delivered(through=3,confirmed=True)==0 and service.backlog()==3

def test_contract_8(service):
    service.drain();assert service.prune_delivered(through=2,confirmed=True,limit=1)==1

def test_contract_9(service):
    service.drain();assert service.prune_delivered(through=3,confirmed=True,name='a')==2
    with service.db.transaction() as s:assert s.get(OutboxEvent,2) is not None

def test_contract_10(service):
    with pytest.raises(ValueError):service.backlog(name='')
