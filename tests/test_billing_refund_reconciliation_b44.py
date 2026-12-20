import pytest
from pyweb.billing_refund_reconciliation import refund_balance
def row(id='a',amount=20,state='succeeded'): return dict(id=id,amount_minor=amount,state=state)

def test_settled():
    assert refund_balance(100,[row()])['refunded_minor']==20

def test_pending():
    assert refund_balance(100,[row(state='pending')])['pending_minor']==20

def test_failed():
    assert refund_balance(100,[row(state='failed')])['available_minor']==100

def test_cancelled():
    assert refund_balance(100,[row(state='cancelled')])['available_minor']==100

def test_overallocated():
    assert refund_balance(10,[row()])['overallocated']

def test_duplicate():
    with pytest.raises(ValueError): refund_balance(100,[row(),row()])

def test_missing_fields():
    with pytest.raises(ValueError): refund_balance(100,[{}])

def test_invalid_state_type():
    with pytest.raises(ValueError): refund_balance(100,[row(state=[])])

def test_amount_cap():
    with pytest.raises(ValueError): refund_balance(100,[row(amount=10**15+1)])

def test_inventory_cap():
    with pytest.raises(ValueError): refund_balance(100,[row(),row('b')],maximum=1)
