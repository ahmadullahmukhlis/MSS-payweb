import pytest
from pyweb import auth_session_inventory as m
from types import SimpleNamespace
from contextlib import nullcontext
def auth(rows):
    return SimpleNamespace(db=SimpleNamespace(transaction=lambda:nullcontext(SimpleNamespace(scalars=lambda q:iter(rows)))))
def policy(actor,uid):return actor==uid

def test_validate_user_id():
    with pytest.raises(ValueError):m.validate_user_id(True)

def test_authorize_inventory():
    with pytest.raises(PermissionError):m.authorize_inventory(2,1,policy)

def test_session_expiries():
    assert m.session_expiries(auth([20,30]),1,actor=1,authorize=policy,clock=lambda:10,limit=1)["truncated"]

def test_remaining_lifetimes():
    assert m.sample_remaining_lifetimes({"expires":[20,30],"now":10})==(10,20)

def test_expiry_bounds():
    assert m.expiry_bounds({"expires":[]}) is None

def test_expiring_count():
    assert m.expiring_count({"expires":[20,30],"now":10},10)==1

def test_inventory_report():
    assert m.expiry_sample_report({"expires":[20],"now":10,"truncated":False})["sample_count"]==1

def test_authorized_session_report():
    assert m.authorized_session_report(auth([20]),1,actor=1,authorize=policy,clock=lambda:10)["expiring"]==1

def test_require_complete_inventory():
    with pytest.raises(RuntimeError):m.require_complete_expiry_sample({"truncated":True})

def test_require_session_capacity():
    assert m.require_session_capacity({"expires":[20],"truncated":False},3)==2
