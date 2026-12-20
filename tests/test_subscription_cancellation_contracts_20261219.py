import pytest
from pyweb import billing_subscription_cancellation_policy as m
from types import SimpleNamespace
from contextlib import nullcontext
def auth(row):
    return SimpleNamespace(db=SimpleNamespace(transaction=lambda:nullcontext(SimpleNamespace(get=lambda *a:row))))
def row():return SimpleNamespace(customer="c",status="active")
class Checkout:
    def cancel(self,identity):return "cancelled"

def test_validate_identity():
    with pytest.raises(ValueError):m.validate_identity("bad\n")

def test_validate_statuses():
    with pytest.raises(ValueError):m.validate_statuses(["canceled"])

def test_cancellation_eligible():
    assert not m.cancellation_eligible("canceled")

def test_owned_subscription():
    assert m.owned_subscription(auth(row()),"u","s",customer_for=lambda u:"c",authorize=lambda *a:True)["status"]=="active"

def test_cancellation_preview():
    assert m.cancellation_preview(auth(row()),"u","s",customer_for=lambda u:"c",authorize=lambda *a:True)["eligible"]

def test_require_eligible():
    with pytest.raises(ValueError):m.require_eligible({"eligible":False})

def test_validate_confirmation():
    with pytest.raises(ValueError):m.validate_confirmation("s","other")

def test_cancellation_result():
    assert m.cancellation_result("s","cancelled")["id"]=="s"

def test_cancel_confirmed():
    assert m.cancel_confirmed(auth(row()),Checkout(),"u","s",confirmation="s",customer_for=lambda u:"c",authorize=lambda *a:True)["provider_status"]=="cancelled"

def test_cancellation_response():
    assert m.cancellation_response({"id":"s","provider_status":"cancelled"}).headers["cache-control"]=="no-store"
