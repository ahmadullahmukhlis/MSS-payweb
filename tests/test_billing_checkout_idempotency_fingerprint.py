import pytest
from pyweb.billing_checkout_idempotency_fingerprint import create_checked
def test_conflict():
    class Store:
        def __init__(self):self.values={}
        def reserve(self,k,f):return self.values.setdefault(k,f)==f
    class Checkout:
        def create(self,p,c,k,mode):return k
    store=Store()
    data=dict(principal="u1",request_id="r1",plan="basic",customer="cus_1")
    key=create_checked(Checkout(),store,**data)
    assert create_checked(Checkout(),store,**data)==key
    with pytest.raises(ValueError):create_checked(Checkout(),store,**{**data,"plan":"pro"})
