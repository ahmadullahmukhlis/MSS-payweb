import pytest
from pyweb import billing_ledger_validation as m
def row(ref,amount,currency="usd"):return {"reference":ref,"amount_minor":amount,"currency":currency}
def result():return m.reconcile([row("a",1),row("b",2)],[row("a",1),row("c",3)])

def test_bounded_reconcile():
    with pytest.raises(ValueError):
        m.bounded_reconcile([row("a",1),row("b",2)],[],limit=1)

def test_missing_references():
    assert m.missing_references(result())==("b",)

def test_unexpected_references():
    assert m.unexpected_references(result())==("c",)

def test_amount_mismatches():
    assert m.amount_mismatches(m.reconcile([row("a",1)],[row("a",2)]))==("a",)

def test_currency_mismatches():
    assert m.currency_mismatches(m.reconcile([row("a",1)],[row("a",1,"eur")]))==("a",)

def test_nonzero_differences():
    assert m.nonzero_differences(result())=={"USD":-1}

def test_is_reconciled():
    assert not m.is_reconciled(m.reconcile([row("a",1)],[row("b",1)]))

def test_require_reconciled():
    with pytest.raises(RuntimeError):
        m.require_reconciled(result())

def test_reconciliation_summary():
    assert m.reconciliation_summary(result())["missing"]==1

def test_reconciliation_report():
    assert m.reconciliation_report([row("a",1)],[row("a",1)])["summary"]["balanced"]
