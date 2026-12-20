import pytest
from pyweb import billing_refund_reconciliation as m
def rows():return [{"id":"a","amount_minor":30,"state":"succeeded"},{"id":"b","amount_minor":20,"state":"pending"}]

def test_validate_refunds():
    with pytest.raises(ValueError):m.validate_refunds(rows(),limit=1)

def test_refund_state_totals():
    assert m.refund_state_totals(rows())["pending"]==20

def test_refund_state_counts():
    assert m.refund_state_counts(rows())=={"succeeded":1,"pending":1}

def test_refund_report():
    assert m.refund_state_report(100,rows())["available_minor"]==50

def test_require_balanced_refunds():
    with pytest.raises(ValueError):m.require_balanced_refund_report(40,rows())

def test_refund_capacity():
    assert not m.refund_capacity(100,rows(),51)["allowed"]

def test_require_refund_capacity():
    assert m.require_refund_capacity(100,rows(),50)["allowed"]

def test_refund_changes():
    assert m.refund_changes(rows(),rows()[:1])["removed"]==("b",)

def test_pending_refunds():
    assert m.pending_refunds(rows())==("b",)

def test_reconcile_settled_total():
    assert m.reconcile_settled_total(100,rows(),30)["matched"]
