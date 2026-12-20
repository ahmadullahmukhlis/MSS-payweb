import pytest
from pyweb.database import Database
from pyweb.scheduler_execution_history import ScheduleHistory,ScheduleExecution
@pytest.fixture
def h():
    d=Database('sqlite://');ScheduleExecution.__table__.create(d.engine)
    history=ScheduleHistory(d,clock=lambda:10)
    with d.transaction() as s:
        for i,n,state,finished in [('a','x','completed',5),('b','x','failed',8),('c','x','running',None),('d','y','completed',5)]:
            s.add(ScheduleExecution(id=i,name=n,state=state,started=1,finished=finished))
    yield history;d.engine.dispose()

def test_contract_1(h):
    assert h.counts('x')=={'completed':1,'failed':1,'running':1}

def test_contract_2(h):
    assert h.counts('missing')=={}

def test_contract_3(h):
    assert [r['id'] for r in h.recent('x',state='failed')]==['b']

def test_contract_4(h):
    assert len(h.recent('x',limit=1))==1

def test_contract_5(h):
    with pytest.raises(ValueError):h.recent('x',state='unknown')

def test_contract_6(h):
    with pytest.raises(PermissionError):h.prune('x',before=10)

def test_contract_7(h):
    assert h.prune('x',before=8,confirmed=True)==1 and h.counts('x')=={'failed':1,'running':1}

def test_contract_8(h):
    assert h.prune('x',before=10,confirmed=True,limit=1)==1 and len(h.recent('x'))==2

def test_contract_9(h):
    assert h.prune('x',before=10,confirmed=True)==2 and h.counts('x')=={'running':1} and h.counts('y')=={'completed':1}

def test_contract_10(h):
    assert h.wrap('x',lambda:42)()==42 and h.counts('x')['completed']==2
