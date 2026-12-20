import pytest
from pyweb import billing_invoice_state_machine as m
from unittest.mock import patch
def states():return m.InvoiceStates(None)

def test_known_states():
    assert "draft" in states().known_states()

def test_allowed_targets():
    assert states().allowed_targets("draft")==("open","void")

def test_can_transition():
    assert not states().can_transition("paid","draft")

def test_is_terminal():
    assert states().is_terminal("paid")

def test_state_report():
    s=states()
    with patch.object(s,"get",return_value=("open",2)):assert s.state_report("i")["revision"]==2

def test_require_state():
    s=states()
    with patch.object(s,"get",return_value=None),pytest.raises(LookupError):s.require_state("i")

def test_plan_transition():
    s=states()
    with patch.object(s,"get",return_value=("draft",0)):assert s.plan_transition("i","open")["expected"]=="draft"

def test_apply_transition():
    s=states()
    with patch.object(s,"transition",return_value=True):assert s.apply_transition({"identity":"i","expected":"draft","target":"open","revision":0})

def test_transition_or_conflict():
    s=states()
    with patch.object(s,"apply_transition",return_value=False),pytest.raises(RuntimeError):s.transition_or_conflict({})

def test_matches_revision():
    s=states()
    with patch.object(s,"get",return_value=("draft",0)):assert s.matches_revision("i","draft",0)
