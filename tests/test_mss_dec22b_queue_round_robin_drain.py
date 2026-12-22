from pyweb import queue_worker_bounded_drain as m
from types import SimpleNamespace
def queues():
    return {'a':SimpleNamespace(once=lambda:True),'b':SimpleNamespace(once=lambda:True)}
def plan():return m.drain_fair(queues(),max_iterations=3,clock=lambda:0)

def test_drain_fair():
    assert plan()['counts']=={'a':2,'b':1}

def test_drain_fair_validate():
    assert m.drain_fair_validate(plan())['reason']=='limit'

def test_drain_fair_total():
    assert m.drain_fair_total(plan())==3

def test_drain_fair_pending():
    assert m.drain_fair_pending(plan())==('a','b')

def test_drain_fair_require_idle():
    assert m.drain_fair_require_idle(m.drain_fair({'a':SimpleNamespace(once=lambda:False)},clock=lambda:0))['reason']=='idle'

def test_drain_fair_remaining():
    assert m.drain_fair_remaining(plan(),5)==2

def test_drain_fair_resume():
    assert m.drain_fair_resume(queues(),plan(),max_iterations=1,clock=lambda:0)['counts']=={'a':3,'b':1}

def test_drain_fair_summary():
    assert m.drain_fair_summary(plan())['processed']==3

def test_drain_fair_checkpoint():
    assert m.drain_fair_checkpoint(plan())['idle']==[]

def test_drain_fair_authorized():
    assert m.drain_fair_authorized(queues(),actor=1,authorize=lambda *v:True,max_iterations=1,clock=lambda:0)['counts']=={'a':1,'b':0}
