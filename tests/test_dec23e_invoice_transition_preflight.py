import pytest
from pyweb.billing_invoice_transitions import *
class Stub(InvoiceBilling):
    def __init__(self): self.status="draft"
    def _permit(self,principal,customer,action):
        if principal!="owner": raise PermissionError("Denied")
    def _owned(self,path,invoice,kind,customer): return {"status":self.status}
    def transition(self,principal,customer,invoice,action,*,request_id):
        return {"status":invoice_transition_states(action)[1]}

def test_states():
    assert invoice_transition_states("finalize")==("draft","open")

def test_actions():
    assert invoice_available_actions("paid")==()

def test_decision():
    assert invoice_transition_decision("open","finalize")["already_applied"]

def test_preflight():
    assert invoice_transition_preflight(Stub(),"owner","cus_x","in_x","finalize")["allowed"]

def test_require():
    with pytest.raises(ValueError): invoice_require_transition(Stub(),"owner","cus_x","in_x","void")

def test_digest():
    report=invoice_transition_preflight(Stub(),"owner","cus_x","in_x","finalize")
    assert len(invoice_transition_digest(report))==64

def test_plan():
    assert invoice_review_plan(Stub(),"owner","cus_x","in_x","finalize")["plan"]["target"]=="open"

def test_confirm():
    s=Stub();d=invoice_review_plan(s,"owner","cus_x","in_x","finalize")["digest"]
    assert invoice_confirmed_transition(s,"owner","cus_x","in_x","finalize",request_id="r",expected_digest=d)["status"]=="open"
    s.status="open"
    with pytest.raises(ValueError): invoice_confirmed_transition(s,"owner","cus_x","in_x","finalize",request_id="r",expected_digest=d)

def test_batch():
    assert len(invoice_batch_preflight(Stub(),"owner","cus_x",[("in_x","finalize"),("in_y","void")]))==2

def test_report():
    assert invoice_batch_report(Stub(),"owner","cus_x",[("in_x","void")])["blocked"]==("in_x",)
