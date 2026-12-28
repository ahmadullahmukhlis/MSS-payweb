import pytest
from pyweb import queue_pending_reschedule as m
from unittest.mock import patch
from types import SimpleNamespace
from contextlib import nullcontext
def queue():
    row=SimpleNamespace(state="pending",group_id=None,available=10,lease_until=None,lease_token=None)
    return SimpleNamespace(db=SimpleNamespace(transaction=lambda:nullcontext(SimpleNamespace(get=lambda *a:row))))
def allow(*a):return True

def test_validate_schedule():
    with pytest.raises(ValueError):m.validate_schedule(1,-1)

def test_eligible_for_schedule():
    assert not m.eligible_for_schedule(SimpleNamespace(state="running",group_id=None))
    for fields in ({"lease_until":100},{"lease_token":"active"},{"group_id":"group"}):
        values={"state":"pending","group_id":None,"lease_until":None,"lease_token":None}
        values.update(fields)
        assert not m.eligible_for_schedule(SimpleNamespace(**values))

def test_schedule_preview():
    assert m.schedule_preview(queue(),1,20,actor=1,authorize=allow)["previous"]==10

def test_schedule_delay():
    assert m.schedule_delay(3,clock=lambda:10.1)==14

def test_validate_batch():
    with pytest.raises(ValueError):m.validate_batch([(1,2),(1,3)])

def test_preview_batch():
    assert m.preview_batch(queue(),[(1,20)],actor=1,authorize=allow)[0]["eligible"]

def test_reschedule_confirmed():
    with pytest.raises(PermissionError):m.reschedule_confirmed(None,1,20,actor=1,authorize=allow,confirmed=False)

def test_reschedule_batch():
    with patch.object(m,"reschedule",return_value=True):assert m.reschedule_batch(None,[(1,20)],actor=1,authorize=allow,confirmed=True)[0]["applied"]

def test_schedule_report():
    assert m.schedule_report([{"id":1,"applied":False}])["skipped"]==(1,)

def test_reschedule_report():
    with patch.object(m,"reschedule",return_value=True):assert m.reschedule_report(None,[(1,20)],actor=1,authorize=allow,confirmed=True)["applied"]==(1,)
