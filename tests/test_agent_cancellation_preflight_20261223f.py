import pytest
from unittest.mock import Mock,MagicMock
from pyweb import agent_run_cancel as m
def service():
    runs=Mock(spec=m.AgentRuns);runs.db.transaction.return_value=MagicMock();return runs
def row(i='a'*32,t=1):return {'id':i,'updated':t}

def test_cancel_identity():
    assert m.cancel_identity('u','a'*32)==('u','a'*32)

def test_cancel_selection():
    with pytest.raises(ValueError):m.cancel_selection('u',['a'*32,'a'*32])

def test_cancel_plan():
    with pytest.raises(PermissionError):m.cancel_plan(service(),'u',['a'*32],actor=1,authorize=lambda *a:False)

def test_validate_cancel_plan():
    assert m.validate_cancel_plan('u',[row()])==(row(),)

def test_cancel_plan_digest():
    assert len(m.cancel_plan_digest('u',[row()]))==64

def test_cancel_plan_report():
    assert m.cancel_plan_report('u',[row()])['count']==1

def test_apply_cancel_plan():
    with pytest.raises(ValueError):m.apply_cancel_plan(service(),'u',[row()],actor=1,authorize=lambda *a:True,expected='bad')

def test_cancel_pending_batch():
    with pytest.raises(ValueError):m.cancel_pending_batch(service(),'u',[],actor=1,authorize=lambda *a:True)

def test_cancel_plan_before():
    assert m.cancel_plan_before('u',[row(t=2)],2)==()

def test_cancel_require_count():
    with pytest.raises(ValueError):m.cancel_require_count('u',[row()],2)
