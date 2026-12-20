import pytest
from pyweb import inertia_authenticated_history_policy as m
from starlette.requests import Request
def request():
    return Request({"type":"http","method":"GET","path":"/home","query_string":b"","headers":[(b"x-inertia",b"true")],"scheme":"https","server":("test",443)})
def page(**options):return m.PrivateInertia().render(request(),"Home",{},**options)

def test_history_options():
    assert m.history_options(clear=True)=={"encrypt_history":True,"clear_history":True}

def test_history_flags():
    assert m.history_flags({"encryptHistory":True,"clearHistory":False})=={"encrypted":True,"cleared":False}

def test_response_history():
    assert m.response_history(page())["encrypted"]

def test_require_encrypted():
    assert m.require_encrypted(page()).status_code==200

def test_require_cleared():
    with pytest.raises(AssertionError):m.require_cleared(page())

def test_render_private():
    assert m.response_history(m.render_private(m.Inertia(),request(),"Home"))["encrypted"]

def test_render_after_logout():
    assert m.response_history(m.render_after_logout(m.Inertia(),request(),"Home"))["cleared"]

def test_render_authorized_private():
    with pytest.raises(PermissionError):m.render_authorized_private(m.Inertia(),request(),"Home",authorize=lambda *a:False)

def test_history_report():
    assert m.history_report([page(),page(clear_history=True)])=={"pages":2,"encrypted":2,"cleared":1}

def test_ClearingInertia():
    assert m.response_history(m.ClearingInertia().render(request(),"Home"))=={"encrypted":True,"cleared":True}
