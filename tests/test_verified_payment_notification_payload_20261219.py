import pytest
from pyweb import billing_payment_notifications as m
import hashlib,hmac,json
def event():
    return {"id":"evt_a","type":"invoice.payment_action_required","data":{"object":{"object":"invoice","customer":"cus_a","id":"in_a","payment_intent":"pi_a"}}}
def signed(value):
    body=json.dumps(value).encode();secret=b"test-secret"
    signature="t=100,v1="+hmac.new(secret,b"100."+body,hashlib.sha256).hexdigest()
    return body,signature,secret

def test_validate_verification_clock():
    with pytest.raises(ValueError):m.validate_verification_clock(float("nan"))

def test_is_payment_action_event():
    assert m.is_payment_action_event(event())

def test_validate_notification_payload():
    with pytest.raises(ValueError):m.validate_notification_payload({})

def test_project_action_event():
    assert m.project_action_event(event())["payment"]=="pi_a"

def test_verified_action_payload():
    assert m.verified_action_payload(*signed(event()),now=100)["invoice"]=="in_a"

def test_notification_key():
    assert len(m.notification_key(m.project_action_event(event())))==64

def test_notification_metadata():
    assert "customer" not in m.notification_metadata(m.project_action_event(event()))

def test_delivery_eligible():
    assert not m.delivery_eligible(m.project_action_event(event()),{}, {})

def test_checked_notification_handler():
    assert m.checked_notification_handler(None,lambda c:None,lambda *a:None)(m.project_action_event(event())) is False

def test_notification_report():
    assert m.notification_report(None)=={"accepted":False,"key":None}
