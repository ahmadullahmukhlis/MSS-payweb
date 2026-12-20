import pytest
from itertools import repeat
from pyweb.database import Database
from pyweb.queue import Queue,Job
from pyweb.queue_deadletter_inspection import DeadLetters
@pytest.fixture
def service():
    db=Database('sqlite://');Job.__table__.create(db.engine)
    with db.transaction() as s:
        for i,n,state in [(1,'a','failed'),(2,'b','failed'),(3,'a','pending')]:s.add(Job(id=i,name=n,state=state,payload='null',available=0,error='synthetic'))
    yield DeadLetters(Queue(db))
    db.engine.dispose()
class Fake:
    def __init__(self):self.calls=[]
    def retry(self,i):self.calls.append(i);return True

def test_contract_1(service):
    assert [r['id'] for r in service.list()]==[1,2]

def test_contract_2(service):
    assert [r['id'] for r in service.list(name='a')]==[1]

def test_contract_3(service):
    assert [r['id'] for r in service.list(after=1)]==[2]

def test_contract_4(service):
    assert len(service.list(limit=1))==1

def test_contract_5(service):
    assert 'error' not in service.list(include_error=False)[0]

def test_contract_6(service):
    assert service.list()[0]['error']=='synthetic'

def test_contract_7(service):
    f=Fake();assert DeadLetters(f).replay([2,2,3])=={2:True,3:True} and f.calls==[2,3]

def test_contract_8(service):
    f=Fake()
    with pytest.raises(ValueError):DeadLetters(f).replay([1,True])
    assert f.calls==[]

def test_contract_9(service):
    with pytest.raises(ValueError):service.replay(repeat(1))

def test_contract_10(service):
    with pytest.raises(ValueError):service.list(include_error=1)
