import hashlib
import hmac
import pytest
from pyweb.webhook_replay_window import signing_digest,verify
from pyweb.webhook_rotating_signature_keys import WebhookKey,RotatingWebhookKeys,verify_rotation_header,rotation_signature_header
from pyweb.mail_inbound_http import signed_mail_body,mail_signature_header

SECRET=b"x"*32
def keys():return RotatingWebhookKeys({"k":WebhookKey(SECRET,1,10000)})
def test_legacy_digest():
    assert signing_digest(b"abc",100,SECRET)==hmac.new(SECRET,b"100.abc",hashlib.sha256).hexdigest()
def test_default_limit():
    with pytest.raises(ValueError):signing_digest(b"x"*1048577,100,SECRET)
def test_opt_in_limit():
    body=b"x"*1048577
    sig=signing_digest(body,100,SECRET,max_bytes=len(body))
    assert verify(body,100,sig,SECRET,now=100,max_bytes=len(body))
def test_budget_validation():
    for n in (True,0,16777729):
        with pytest.raises(ValueError):signing_digest(b"x",100,SECRET,max_bytes=n)
def test_large_mail():
    raw=b"x"*1048576
    header=mail_signature_header(keys(),"k","provider","id",raw,100)
    assert verify_rotation_header(keys(),signed_mail_body("provider","id",raw),header,now=100,max_bytes=len(raw)+512)
def test_maximum_mail():
    raw=b"x"*16777216
    source="a"*200;identity="b"*200
    header=mail_signature_header(keys(),"k",source,identity,raw,100)
    assert verify_rotation_header(keys(),signed_mail_body(source,identity,raw),header,now=100,max_bytes=len(raw)+512)
def test_id_binding():
    header=mail_signature_header(keys(),"k","provider","a",b"x",100)
    assert not verify_rotation_header(keys(),signed_mail_body("provider","b",b"x"),header,now=100)
def test_expired_signature():
    header=mail_signature_header(keys(),"k","provider","a",b"x",100)
    assert not verify_rotation_header(keys(),signed_mail_body("provider","a",b"x"),header,now=401)
def test_default_rotation_unchanged():
    body=b"x"*1048577
    header=rotation_signature_header(keys(),"k",body,100,max_bytes=len(body))
    assert not verify_rotation_header(keys(),body,header,now=100)
def test_tampered_body():
    header=mail_signature_header(keys(),"k","provider","a",b"x",100)
    assert not verify_rotation_header(keys(),signed_mail_body("provider","a",b"y"),header,now=100)
