import pytest
from pyweb import billing_refund_reconciliation as m
def refunds():return [{"id":"a","amount_minor":20,"state":"succeeded"},{"id":"b","amount_minor":10,"state":"pending"}]

def test_bounded_refund_balance():
    assert m.bounded_refund_balance(100,refunds())["available_minor"]==70

def test_validate_balance():
    assert m.validate_balance(m.refund_balance(100,refunds()))["pending_minor"]==10

def test_reserved_minor():
    assert m.reserved_minor(m.refund_balance(100,refunds()))==30

def test_overallocated_minor():
    assert m.overallocated_minor(m.refund_balance(10,refunds()))==20

def test_can_refund():
    assert not m.can_refund(m.refund_balance(100,refunds()),71)

def test_require_refundable():
    with pytest.raises(ValueError):
        m.require_refundable(m.refund_balance(100,refunds()),71)

def test_settlement_ratio():
    from fractions import Fraction
    assert m.settlement_ratio(m.refund_balance(100,refunds()))==Fraction(1,5)

def test_balance_changes():
    assert m.balance_changes(m.refund_balance(100,[]),m.refund_balance(100,refunds()))["available_minor"]==-30

def test_refund_report():
    assert m.refund_report(10,refunds())["excess_minor"]==20

def test_require_balanced_refunds():
    with pytest.raises(ValueError):
        m.require_balanced_refunds(m.refund_balance(10,refunds()))
