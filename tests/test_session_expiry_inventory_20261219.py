import pytest
from pyweb import auth_session_inventory as m
from types import SimpleNamespace
from contextlib import nullcontext
from fastapi import FastAPI
from fastapi.testclient import TestClient
def auth(rows=(110,120)):
    s=SimpleNamespace(scalars=lambda q:iter(rows))
    return SimpleNamespace(db=SimpleNamespace(transaction=lambda:nullcontext(s)),current_user=lambda:{"id":1})

def test_validate_inventory():
    with pytest.raises(ValueError):m.validate_inventory(1,0,True)

def test_inventory_clock():
    assert m.inventory_clock(lambda:100.5)==100

def test_expiry_page():
    assert m.expiry_page(auth(),1,now=100,limit=1)["truncated"]

def test_remaining_lifetimes():
    assert m.remaining_lifetimes({"as_of":100,"expires":[105]})==(5,)

def test_expiry_buckets():
    assert m.expiry_buckets({"as_of":100,"expires":[105,500]},soon=10)=={"within_window":1,"beyond_window":1}

def test_expiry_report():
    assert m.expiry_report({"as_of":100,"expires":[],"truncated":False})["next_expiry_seconds"] is None

def test_require_complete_inventory():
    with pytest.raises(ValueError):m.require_complete_inventory({"truncated":True})

def test_authorized_inventory():
    with pytest.raises(PermissionError):m.authorized_inventory(None,1,actor=1,authorize=lambda *a:False,clock=lambda:100)

def test_inventory_report():
    assert m.inventory_report(auth(),1,actor=1,authorize=lambda *a:True,clock=lambda:100)["observed"]==2

def test_expiry_inventory_router():
    a=FastAPI();a.include_router(m.expiry_inventory_router(auth(),clock=lambda:100));r=TestClient(a).get("/auth/session/expiry-inventory");assert r.json()["observed"]==2 and r.headers["cache-control"]=="no-store"
