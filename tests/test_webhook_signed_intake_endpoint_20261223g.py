import pytest
from pyweb import webhook_signed_intake_endpoint as m
from pyweb.webhook_rotating_signature_keys import RotatingWebhookKeys,WebhookKey,rotation_signature_header
def test_payload():
    ring=RotatingWebhookKeys({"v1":WebhookKey(b"x"*32,0,1000)})
    body=b'{"id":"event"}'
    sig=rotation_signature_header(ring,"v1",body,100)
    assert m.event_identity(m.verified_payload(ring,body,sig,now=100))=="event"
    with pytest.raises(PermissionError):m.verified_payload(ring,b'{}',sig,now=100)
def test_receipt():
    assert m.webhook_receipt(False).status_code==200
    with pytest.raises(ValueError):m.signature_from_headers([])
