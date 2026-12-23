import pytest
from unittest.mock import Mock
from pyweb import cashier_refund_detail as m
def row(i='re_a',amount=20,status='succeeded'):return {'id':i,'payment_intent':'pi_a','status':status,'currency':'usd','amount':amount,'created':100}
def service():
    b=Mock(spec=m.StripeBilling);b.REFUND_FIELDS=m.StripeBilling.REFUND_FIELDS;b._call.return_value=row();return b

def test_refund_selection():
    with pytest.raises(ValueError):m.refund_selection(['re_a','re_a'])

def test_refund_summary_checked():
    assert m.refund_summary_checked(row(),payment='pi_a')['amount']==20

def test_refund_detail_batch():
    assert m.refund_detail_batch(service(),1,'cus_a','pi_a',['re_a'])[0]['id']=='re_a'

def test_refund_checked_inventory():
    with pytest.raises(ValueError):m.refund_checked_inventory([row(),row()])

def test_refund_status_totals():
    assert m.refund_status_totals([row()])=={'usd':{'succeeded':20}}

def test_refund_successful_amount():
    assert m.refund_successful_amount([row(),row('re_b',10,'pending')],currency='usd')==20

def test_refund_payment_reconcile():
    assert m.refund_payment_reconcile('pi_a',[row()],currency='usd',received_minor=100)['remaining_minor']==80

def test_refund_inventory_changes():
    assert m.refund_inventory_changes([row()],[row(status='pending')])['changed']==('re_a',)

def test_refund_require_terminal():
    with pytest.raises(RuntimeError):m.refund_require_terminal([row(status='pending')])

def test_refund_reconcile_customer():
    b=service();b._owned.return_value={'currency':'usd','amount_received':100};assert m.refund_reconcile_customer(b,1,'cus_a','pi_a',['re_a'])['refunded_minor']==20
