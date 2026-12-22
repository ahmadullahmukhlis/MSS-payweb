from pyweb import mail_delivery_receipt as m
from datetime import datetime,timezone,timedelta
import pytest
now=datetime(2026,1,1,tzinfo=timezone.utc)
a=m.DeliveryReceipt('m',('a@example.com',),('b@example.com',),now)
b=m.DeliveryReceipt('m',('b@example.com',),(),now+timedelta(seconds=1))

def test_receipt_require_recipients():
    assert m.receipt_require_recipients(a,['a@example.com','b@example.com'])==a

def test_receipt_attempt_chain():
    assert m.receipt_attempt_chain([a,b])[-1].complete

def test_receipt_chain_report():
    assert m.receipt_chain_report([a,b])['elapsed_seconds']==1

def test_receipt_attempt_budget():
    assert m.receipt_attempt_budget([a],maximum=2)['retry_allowed']

def test_receipt_retry_candidates():
    assert m.receipt_retry_candidates([a])=={'m':('b@example.com',)}

def test_receipt_reconcile():
    assert m.receipt_reconcile([a,b],{'m':['a@example.com','b@example.com']})['m'].complete

def test_receipt_reconciliation_report():
    assert m.receipt_reconciliation_report([a,b],{'m':['a@example.com','b@example.com']})['incomplete']==()

def test_receipt_require_reconciled():
    assert m.receipt_require_reconciled([a,b],{'m':['a@example.com','b@example.com']})['m'].complete

def test_receipt_retry_delta():
    assert m.receipt_retry_delta(a,b)=={'newly_accepted':1,'remaining':0}

def test_receipt_retry_authorized():
    assert m.receipt_retry_authorized([a],actor='admin',authorize=lambda *v:True)=={'m':('b@example.com',)}

def test_wrong_recipient():
    with pytest.raises(ValueError): m.receipt_reconcile([a],{'m':['a@example.com']})
