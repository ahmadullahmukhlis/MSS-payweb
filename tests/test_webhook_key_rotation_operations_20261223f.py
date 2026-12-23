import pytest
from pyweb import webhook_rotating_signature_keys as m
from pyweb.webhook_replay_window import signing_digest
SECRET=b'x'*32
R=m.RotatingWebhookKeys({'old':m.WebhookKey(SECRET,0,1000),'new':m.WebhookKey(b'y'*32,500,2000)})

def test_rotation_key_status():
    assert m.rotation_key_status(R,'new',100)=='pending'

def test_rotation_active_ids():
    assert m.rotation_active_ids(R,600)==('new','old')

def test_rotation_inventory():
    assert 'secret' not in m.rotation_inventory(R,600)[0]

def test_rotation_next_transition():
    assert m.rotation_next_transition(R,600)==1000

def test_rotation_coverage():
    assert m.rotation_coverage(R,0,2200)==((2000,2200),)

def test_rotation_require_coverage():
    with pytest.raises(ValueError): m.rotation_require_coverage(R,0,2200)

def test_rotation_signature_header():
    assert m.rotation_signature_header(R,'old',b'x',100).startswith('kid=old,t=100,')

def test_parse_rotation_header():
    assert m.parse_rotation_header(m.rotation_signature_header(R,'old',b'x',100))[:2]==('old',100)

def test_verify_rotation_header():
    h=m.rotation_signature_header(R,'old',b'x',100);assert m.verify_rotation_header(R,b'x',h,now=101) and not m.verify_rotation_header(R,b'y',h,now=101)

def test_verify_rotation_and_claim():
    assert not m.verify_rotation_and_claim(R,None,'test',b'x','bad',now=1,event_id_from_body=lambda b:'id')
