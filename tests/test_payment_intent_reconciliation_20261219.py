import pytest
from pyweb import billing_payment_intents as m
from types import SimpleNamespace
def row(status="succeeded",amount=100):
    return {"id":"pi_a","status":status,"amount":amount,"currency":"usd","client_secret":"private"}

def test_validate_expected_payment():
    with pytest.raises(ValueError):m.validate_expected_payment("pi_a",100,"USD")

def test_payment_snapshot():
    assert "client_secret" not in m.payment_snapshot(row())

def test_payment_phase():
    assert m.payment_phase("requires_capture")=="authorized"

def test_payment_differences():
    assert m.payment_differences(row(),"pi_a",101,"usd")==("amount",)

def test_payment_reconciliation():
    assert not m.payment_reconciliation(row("processing"),"pi_a",100,"usd")["ready_for_review"]

def test_require_reconciled_payment():
    with pytest.raises(ValueError):m.require_reconciled_payment(row("requires_capture"),"pi_a",100,"usd")

def test_retrieve_reconciled_payment():
    b=SimpleNamespace(retrieve=lambda *a,**k:row());assert m.retrieve_reconciled_payment(b,1,"cus_a","pi_a",amount=100,currency="usd")["ready_for_review"]

def test_validate_payment_selection():
    with pytest.raises(ValueError):m.validate_payment_selection([("pi_a",1,"usd")]*2)

def test_reconcile_payments():
    b=SimpleNamespace(retrieve=lambda *a,**k:row());assert len(m.reconcile_payments(b,1,"cus_a",[("pi_a",100,"usd")]))==1

def test_payment_batch_report():
    assert m.payment_batch_report([m.payment_reconciliation(row(),"pi_a",99,"usd")])["needs_review"]==("pi_a",)
