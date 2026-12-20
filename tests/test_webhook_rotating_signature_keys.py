import pytest
import hmac,hashlib
from pyweb.webhook_rotating_signature_keys import WebhookKey,RotatingWebhookKeys
KEY=b'x'*32
def signature(body=b'a',timestamp=100,key=KEY): return hmac.new(key,str(timestamp).encode()+b'.'+body,hashlib.sha256).hexdigest()
def policy(): return RotatingWebhookKeys({'old':WebhookKey(KEY,0,200),'new':WebhookKey(b'y'*32,100,400)},tolerance=20)

def test_valid():
    assert policy().verify('old',b'a',100,signature(),now=100)

def test_overlap():
    assert policy().verify('new',b'a',100,signature(key=b'y'*32),now=100)

def test_wrong_key():
    assert not policy().verify('new',b'a',100,signature(),now=100)

def test_unknown_key():
    assert not policy().verify('unknown',b'a',100,signature(),now=100)

def test_tampered_body():
    assert not policy().verify('old',b'b',100,signature(),now=100)

def test_expired_key():
    assert not policy().verify('old',b'a',199,signature(timestamp=199),now=200)

def test_future_key():
    assert not policy().verify('new',b'a',99,signature(timestamp=99,key=b'y'*32),now=100)

def test_stale_timestamp():
    assert not policy().verify('old',b'a',100,signature(),now=121)

def test_short_key():
    with pytest.raises(ValueError): RotatingWebhookKeys({'x':WebhookKey(b'x',0,100)})

def test_invalid_window():
    with pytest.raises(ValueError): RotatingWebhookKeys({'x':WebhookKey(KEY,100,100)})
