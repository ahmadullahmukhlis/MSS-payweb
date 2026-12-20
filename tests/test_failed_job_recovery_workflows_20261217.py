import pytest
from pyweb import queue_failed_job_recovery_plan as m
from unittest.mock import patch
def recovery():return m.Recovery(None)

def test_validate_identities():
    with pytest.raises(ValueError):
        recovery().validate_identities([1,1])

def test_preview():
    r=recovery()
    with patch.object(r,"plan",return_value=(1,2)):assert r.preview("mail",limit=2)["next_cursor"]==2

def test_plan_pages():
    r=recovery()
    with patch.object(r,"plan",side_effect=[(1,2),(3,)]):assert list(r.plan_pages("mail",limit=2))==[(1,2),(3,)]

def test_select_pending_retries():
    with pytest.raises(ValueError):
        recovery().select_pending_retries("mail",[0])

def test_apply_checked():
    with pytest.raises(PermissionError):
        recovery().apply_checked("mail",[1])

def test_successful_ids():
    assert m.Recovery.successful_ids({1:True,2:False})==(1,)

def test_unrecovered_ids():
    assert m.Recovery.unrecovered_ids({1:True,2:False})==(2,)

def test_result_report():
    assert recovery().result_report({1:True,2:False})["selected"]==2

def test_apply_report():
    r=recovery()
    with patch.object(r,"apply_checked",return_value={1:True}):assert r.apply_report("mail",[1],confirmed=True)["retried"]==(1,)

def test_require_recovered():
    with pytest.raises(RuntimeError):
        recovery().require_recovered({1:False})
