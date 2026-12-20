import pytest
from pyweb import billing_subscription_provider_reconciliation as m
from types import SimpleNamespace
def record(identity="sub_a",remote="active"):return {"id":identity,"local_status":"active","provider_status":remote,"event_time":10,"matches":remote=="active"}

def test_validate_subscription():
    with pytest.raises(ValueError):m.validate_subscription("x")

def test_validate_selection():
    with pytest.raises(ValueError):m.validate_selection(["sub_a","sub_a"])

def test_validate_customer():
    with pytest.raises(ValueError):m.validate_customer("x")

def test_validate_result():
    assert m.validate_result(record(),"sub_a")["matches"]

def test_inspect_authorized():
    with pytest.raises(PermissionError):m.inspect_authorized(None,"sub_a","cus_a",actor=1,authorize=lambda *a:False)

def test_inspect_batch():
    r=SimpleNamespace(inspect=lambda i,c:record(i));assert len(m.inspect_batch(r,["sub_a"],"cus_a",actor=1,authorize=lambda *a:True))==1

def test_mismatches():
    assert m.mismatches([record(remote="past_due")])==("sub_a",)

def test_reconciliation_report():
    assert m.reconciliation_report([record()])["matched"]==1

def test_require_consistent():
    with pytest.raises(RuntimeError):m.require_consistent([record(remote="past_due")])

def test_reconcile_report():
    r=SimpleNamespace(inspect=lambda i,c:record(i));assert m.reconcile_report(r,["sub_a"],"cus_a",actor=1,authorize=lambda *a:True)["count"]==1
