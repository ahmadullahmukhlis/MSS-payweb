from pyweb import queue_pending_reschedule as m
from unittest.mock import Mock
import pytest
items=[(1,100,110),(2,200,180)]

def test_schedule_plan_limits():
    assert len(m.schedule_plan_limits(items,maximum_advance=20,maximum_delay=10))==2

def test_schedule_plan_digest():
    assert len(m.schedule_plan_digest(items))==64

def test_schedule_plan_verify():
    assert len(m.schedule_plan_verify(items,m.schedule_plan_digest(items)))==2

def test_schedule_plan_checkpoint():
    assert m.schedule_plan_checkpoint(items)['items'][0]['id']==1

def test_schedule_plan_restore():
    assert m.schedule_plan_restore(m.schedule_plan_checkpoint(items))==tuple(items)

def test_schedule_plan_atomic():
    assert _atomic()==(1,2)

def test_schedule_plan_apply_checkpoint():
    assert _atomic(checkpoint=True)==(1,2)

def test_schedule_plan_shift_total():
    assert m.schedule_plan_shift_total(items)==30

def test_schedule_plan_require_total():
    assert len(m.schedule_plan_require_total(items,30))==2

def test_schedule_plan_admission_report():
    assert m.schedule_plan_admission_report(items,maximum_advance=10,maximum_delay=10)['denied']==(2,)

def _atomic(checkpoint=False):
    from contextlib import nullcontext
    from types import SimpleNamespace
    s=Mock();s.get.side_effect=[SimpleNamespace(state='pending',group_id=None,available=100),SimpleNamespace(state='pending',group_id=None,available=200)];s.execute.return_value.rowcount=1
    q=SimpleNamespace(db=SimpleNamespace(transaction=lambda:nullcontext(s)))
    fn=m.schedule_plan_apply_checkpoint if checkpoint else m.schedule_plan_atomic
    return fn(q,m.schedule_plan_checkpoint(items) if checkpoint else items,actor=1,authorize=lambda *v:True,confirmed=True)
