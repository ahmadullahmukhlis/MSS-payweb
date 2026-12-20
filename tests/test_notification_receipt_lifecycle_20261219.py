import pytest
from pyweb import durable_notification_receipts as m
from unittest.mock import Mock
def receipts():
    r=Mock();r.get.return_value={"channel":"email","status":"pending","updated":1};return r
def allow(*a):return True

def test_validate_identity():
    with pytest.raises(ValueError):m.validate_identity("")

def test_allowed_targets():
    assert m.allowed_targets("delivered")==()

def test_validate_transition():
    with pytest.raises(ValueError):m.validate_transition("delivered","pending")

def test_receipt_snapshot():
    assert m.receipt_snapshot(receipts(),"a",actor=1,authorize=allow)["status"]=="pending"

def test_transition_authorized():
    r=receipts();r.transition.return_value=True;assert m.transition_authorized(r,"a","pending","accepted",actor=1,authorize=allow)

def test_require_transition():
    r=receipts();r.transition.return_value=False
    with pytest.raises(RuntimeError):m.require_transition(r,"a","pending","accepted",actor=1,authorize=allow)

def test_receipt_batch():
    assert len(m.receipt_batch(receipts(),["a"],actor=1,authorize=allow))==1

def test_receipt_counts():
    assert m.receipt_counts([{"status":"failed"}])=={"failed":1}

def test_receipt_report():
    assert m.receipt_report(receipts(),["a"],actor=1,authorize=allow)["states"]=={"pending":1}

def test_retry_receipt():
    with pytest.raises(PermissionError):m.retry_receipt(receipts(),"a",actor=1,authorize=allow,confirmed=False)
