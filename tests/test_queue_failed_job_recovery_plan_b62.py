import pytest
from itertools import repeat
from pyweb.database import Database
from pyweb.queue import Job,Queue
from pyweb.queue_failed_job_recovery_plan import Recovery
@pytest.fixture
def service():
    db=Database('sqlite://');Job.__table__.create(db.engine)
    with db.transaction() as s:
        for i,n,g in [(1,'a',None),(2,'b',None),(3,'a','a'*32)]:s.add(Job(id=i,name=n,state='failed',payload='null',available=0,group_id=g,attempts=3))
    yield Recovery(Queue(db));db.engine.dispose()
def apply(s,ids,**kw):return s.apply('a',ids,confirmed=True,standalone_only=True,**kw)

def test_contract_1(service):
    assert service.plan('a')==(1,3)

def test_contract_2(service):
    assert service.plan('a',after=1)==(3,)

def test_contract_3(service):
    assert service.plan('a',limit=1)==(1,)

def test_contract_4(service):
    assert apply(service,[1,2,3,999])=={1:True,2:False,3:False,999:False}

def test_contract_5(service):
    assert apply(service,[1,1])=={1:True}

def test_contract_6(service):
    assert apply(service,[1])=={1:True} and apply(service,[1])=={1:False}

def test_contract_7(service):
    with pytest.raises(PermissionError):service.apply('a',repeat(1))

def test_contract_8(service):
    with pytest.raises(ValueError):apply(service,repeat(1))

def test_contract_9(service):
    with pytest.raises(ValueError):apply(service,[1,True])

def test_contract_10(service):
    with pytest.raises(ValueError):service.apply('a',[1],confirmed=True,standalone_only=1)
