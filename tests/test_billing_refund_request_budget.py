import pytest
from pyweb.billing_refund_request_budget import refund_plan
def row(state='succeeded',amount=20,id='r'): return dict(id=id,amount_minor=amount,state=state)

def test_empty_history():
    assert refund_plan(100,[],30)['remaining_minor']==70

def test_settled():
    assert refund_plan(100,[row()],30)['remaining_minor']==50

def test_pending_reserved():
    assert refund_plan(100,[row('pending')],80)['remaining_minor']==0

def test_failed_not_reserved():
    assert refund_plan(100,[row('failed')],100)['remaining_minor']==0

def test_cancelled_not_reserved():
    assert refund_plan(100,[row('cancelled')],100)['remaining_minor']==0

def test_insufficient():
    with pytest.raises(ValueError): refund_plan(100,[row()],81)

def test_overallocated():
    with pytest.raises(ValueError): refund_plan(10,[row()],1)

def test_minimum():
    with pytest.raises(ValueError): refund_plan(100,[],5,minimum=10)

def test_duplicate_refunds():
    with pytest.raises(ValueError): refund_plan(100,[row(),row()],1)

def test_history_limit():
    with pytest.raises(ValueError): refund_plan(100,[row(),row(id='s')],1,limit=1)
