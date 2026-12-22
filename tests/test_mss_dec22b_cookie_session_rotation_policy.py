from pyweb import http_cookie_prefix_policy as m
from starlette.responses import Response

def test_auth_cookie_rotation_policy():
    assert m.auth_cookie_rotation_policy('__Host-new',['__Host-old'])['name']=='__Host-new'

def test_auth_cookie_rotate():
    assert len(m.auth_cookie_rotate(Response(),'token',m.auth_cookie_rotation_policy('__Host-new',['__Host-old'])).headers.getlist('set-cookie'))==2

def test_auth_cookie_clear_all():
    assert len(m.auth_cookie_clear_all(Response(),m.auth_cookie_rotation_policy('__Host-new',['__Host-old'])).headers.getlist('set-cookie'))==2

def test_auth_cookie_read_rotation():
    assert m.auth_cookie_read_rotation(['__Host-old=abc'],m.auth_cookie_rotation_policy('__Host-new',['__Host-old']))['rotation_required']

def test_auth_cookie_rotation_report():
    assert 'value' not in m.auth_cookie_rotation_report(['__Host-new=abc'],m.auth_cookie_rotation_policy('__Host-new',[]))

def test_auth_cookie_require_current():
    assert m.auth_cookie_require_current(['__Host-new=abc'],m.auth_cookie_rotation_policy('__Host-new',[]))=='abc'

def test_auth_cookie_rotation_dependency():
    assert callable(m.auth_cookie_rotation_dependency(m.auth_cookie_rotation_policy('__Host-new',[])))

def test_auth_cookie_rotation_digest():
    assert len(m.auth_cookie_rotation_digest(m.auth_cookie_rotation_policy('__Host-new',[])))==64

def test_auth_cookie_require_policy():
    assert m.auth_cookie_require_policy(m.auth_cookie_rotation_policy('__Host-new',[]),m.auth_cookie_rotation_digest(m.auth_cookie_rotation_policy('__Host-new',[])))['name']=='__Host-new'

def test_auth_cookie_rotation_changes():
    assert m.auth_cookie_rotation_changes(m.auth_cookie_rotation_policy('__Host-old',[]),m.auth_cookie_rotation_policy('__Host-new',['__Host-old']))['current_changed']
