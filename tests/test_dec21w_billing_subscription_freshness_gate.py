import pytest
from contextlib import contextmanager
from pyweb.billing_subscription_freshness_gate import *
class DB:
    @contextmanager
    def transaction(self):yield self
    def scalars(self,stmt):return ["a"]
def test_customers():
    with pytest.raises(ValueError):entitlement_customers(["a","a"])
def test_batch():assert entitlement_batch(DB(),["a","b"],now=1)=={"a":True,"b":False}
def test_authorized():
    with pytest.raises(PermissionError):entitlement_batch_authorized(None,["a"],actor=1,authorize=lambda *_:False)
def test_partition():assert entitlement_partition({"a":True,"b":False})["denied"]==("b",)
def test_require():
    with pytest.raises(PermissionError):entitlement_require_batch(DB(),["b"],actor=1,authorize=lambda *_:True,now=1)
def test_summary():assert entitlement_batch_summary({"a":True})=={"count":1,"eligible":1,"denied":0}
def test_changes():assert entitlement_batch_changes({"a":False},{"a":True})["granted"]==("a",)
def test_action():assert entitlement_action(DB(),"a",str.upper,actor=1,authorize=lambda *_:True,now=1)=="A"
def test_dep():
    from fastapi import HTTPException
    f=entitlement_batch_dependency(DB(),lambda:None,lambda _:["a"],lambda *_:True)
    with pytest.raises(HTTPException):f(None)
def test_health():assert entitlement_health(DB(),["a"],actor=1,authorize=lambda *_:True,now=1)["eligible"]==1
