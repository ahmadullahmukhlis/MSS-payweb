from pyweb import scheduler_bounded_catchup as m
import pytest
policy={'last_slot':0,'now':60,'period':10,'maximum':2,'jitter':1,'strategy':'oldest'}
def plan():return m.catchup_plan('a',**policy)

def test_catchup_document():
    assert m.catchup_document(plan())['slots']==[10,20]

def test_catchup_restore():
    assert m.catchup_restore(m.catchup_document(plan()))==plan()

def test_catchup_digest():
    assert len(m.catchup_digest(plan()))==64

def test_catchup_verify():
    assert m.catchup_verify(plan(),m.catchup_digest(plan()))==plan()

def test_catchup_pending():
    assert m.catchup_pending(plan(),[10])==(20,)

def test_catchup_checkpoint():
    assert m.catchup_checkpoint(plan(),[10])['completed']==(10,)

def test_catchup_checkpoint_advance():
    assert m.catchup_checkpoint_advance(plan(),m.catchup_checkpoint(plan()),10)['completed']==(10,)

def test_catchup_checkpoint_report():
    assert m.catchup_checkpoint_report(plan(),m.catchup_checkpoint(plan()))['pending']==2

def test_catchup_execute():
    assert m.catchup_execute(plan(),m.catchup_checkpoint(plan()),lambda v:None,lambda v:None)['completed']==(10,20)

def test_catchup_require_no_skips():
    assert m.catchup_require_no_skips(m.CatchupPlan((10,),0,20)).slots==(10,)

