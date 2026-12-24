import hashlib,hmac
from types import SimpleNamespace
import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient
from pyweb.billing_payment_notifications import verify,payment_notification_router,checked_notification_handler

SECRET=b"test"
BODY=b'{"id":"evt_demo","type":"unrelated"}'
STAMP=100
def signature(body):
    return "t=100,v1="+hmac.new(SECRET,b"100."+body,hashlib.sha256).hexdigest()

@pytest.mark.parametrize("now",[float("nan"),float("inf"),True,-1])
def test_invalid_clock(now):
    with pytest.raises(ValueError):verify(BODY,signature(BODY),SECRET,now=now)

def test_invalid_json_number_and_duplicate_key():
    for body in (b'{"id":"evt_demo","type":"x","value":1e999}',
                 b'{"id":"evt_demo","type":"x","value":{"a":1,"a":2}}'):
        with pytest.raises(ValueError):verify(body,signature(body),SECRET,now=STAMP)

def test_route_declared_size_and_cache_headers():
    calls=[]
    app=FastAPI()
    app.include_router(payment_notification_router(SimpleNamespace(handle=lambda body,sig:calls.append(body) or True)))
    with TestClient(app) as c:
        path="/billing/stripe/payment-action-webhook"
        assert c.post(path,content=BODY,headers={"Stripe-Signature":"x","Content-Length":"1048577"}).status_code==413
        assert c.post(path,content=BODY,headers={"Stripe-Signature":"x","Content-Length":"1"}).status_code==400
        r=c.post(path,content=BODY,headers={"Stripe-Signature":"x"})
        assert r.status_code==200 and r.headers["cache-control"]=="no-store"
    assert calls==[BODY]

def test_async_recipient_resolver_rejected():
    async def resolve(customer):return 1
    handler=checked_notification_handler(None,resolve,lambda *a:pytest.fail("notified"))
    with pytest.raises(TypeError):handler({"event_id":"evt_demo","customer":"cus_demo","invoice":"in_demo","payment":"pi_demo"})
