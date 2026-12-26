import hashlib,hmac
import pytest
from pyweb.cashier_paddle import verify_webhook

def signature(body):
    return "ts=100;h1="+hmac.new(b"key",b"100:"+body,hashlib.sha256).hexdigest()

def test_strict_webhooks():
    body=b'{"event_id":"evt_abc","event_type":"transaction.completed","data":{}}'
    for now in (float("nan"),float("inf"),True,-1):
        with pytest.raises(ValueError):verify_webhook(body,signature(body),b"key",now=now)
    for raw in (b'{"event_id":"evt_abc","event_type":"x","data":{"amount":1e999}}',b'{"data":{},"data":{}}'):
        with pytest.raises(ValueError):verify_webhook(raw,signature(raw),b"key",now=100)
