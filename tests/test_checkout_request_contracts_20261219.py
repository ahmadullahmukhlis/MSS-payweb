import pytest
from pyweb import billing_checkout_idempotency_fingerprint as m
class Store:
    def __init__(self):self.keys={}
    def reserve(self,key,fingerprint):
        return self.keys.setdefault(key,fingerprint)==fingerprint
class Checkout:
    def create(self,plan,customer,key,mode):return (plan,customer,key,mode)
def request():return dict(principal="u",request_id="r",plan="p",customer="c",mode="payment")

def test_prepare_checkout():
    assert m.prepare_checkout(**request())["mode"]=="payment"

def test_validate_checkout_request():
    with pytest.raises(ValueError):m.validate_checkout_request({"plan":"p"})

def test_same_request():
    assert m.same_request(request(),request())

def test_request_conflict():
    assert m.request_conflict(request(),{**request(),"plan":"q"})

def test_prepare_checkout_batch():
    assert len(m.prepare_checkout_batch([request(),request()]))==1

def test_reserve_checkout():
    s=Store();m.reserve_checkout(s,request())
    with pytest.raises(ValueError):m.reserve_checkout(s,{**request(),"plan":"q"})

def test_create_authorized():
    with pytest.raises(PermissionError):m.create_authorized(Checkout(),Store(),request(),actor="u",authorize=lambda *a:False)

def test_batch_conflicts():
    assert len(m.batch_conflicts([request(),{**request(),"plan":"q"}]))==1

def test_checkout_batch_report():
    assert m.checkout_batch_report([request(),request()])["unique"]==1

def test_require_distinct_requests():
    with pytest.raises(ValueError):m.require_distinct_requests([request(),request()])
