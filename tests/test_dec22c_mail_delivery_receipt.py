import pytest
from pyweb.mail_delivery_receipt import *
T=datetime(2026,1,1,tzinfo=timezone.utc)
R=DeliveryReceipt("a",("x",),("y",),T)
def test_inventory():assert receipt_expected_recipients(["x"])==("x",)
def test_reconcile():assert receipt_reconcile_recipient_inventory(R,["x","z"])["unexpected"]==("y",)
def test_require():
    with pytest.raises(ValueError):receipt_require_expected(R,["x"])
def test_batch():assert receipt_reconcile_batch([R],{"a":["x","y"],"b":["z"]})["b"]["missing"]==("z",)
def test_totals():assert receipt_reconcile_totals(receipt_reconcile_batch([R],{"a":["x","y"]}))["refused"]==1
def test_gate():
    with pytest.raises(RuntimeError):receipt_require_inventory_reconciled([R],{"a":["x","y"]})
def test_retry():assert receipt_retry_unresolved([R],{"a":["x","y","z"]})=={"a":("z","y")}
def test_window():
    from datetime import timedelta
    assert receipt_time_window([R],T,T+timedelta(seconds=1))==(R,)
def test_age():assert receipt_retry_age([R],T)=={"a":0}
def test_auth():
    with pytest.raises(PermissionError):receipt_reconcile_authorized([R],{"a":["x"]},actor=None,authorize=lambda *_:True)
