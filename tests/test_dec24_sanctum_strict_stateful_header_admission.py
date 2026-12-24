from itertools import repeat
from types import SimpleNamespace
import pytest
from fastapi import HTTPException
from starlette.requests import Request
from pyweb.sanctum_spa import stateful_dependency

def dependency(*,origins=("https://example.test",),abilities=("read",),authorize=lambda *a:True):
    calls=[]
    def session(request):
        calls.append("session")
        raise HTTPException(401,"Session required")
    def bearer(request):
        calls.append("bearer")
        return {"id":1}
    auth=SimpleNamespace(sessions=SimpleNamespace(current=session))
    tokens=SimpleNamespace(require=lambda *a:bearer)
    return stateful_dependency(auth,tokens,origins=origins,abilities=abilities,authorize=authorize),calls

def request(headers=(),method="POST"):
    return Request({"type":"http","method":method,"headers":[(k.encode(),v.encode()) for k,v in headers]})

@pytest.mark.parametrize("origin",["https://example.test?","https://example.test#","https://example.test:",
    "https://example.test:0","https://example.test:99999","https://example.test\n","https://user@example.test","http://example.test"])
def test_invalid_origin_configuration(origin):
    with pytest.raises(ValueError):dependency(origins=[origin])

def test_bounded_configuration():
    with pytest.raises(ValueError):dependency(origins=repeat("https://example.test"))
    with pytest.raises(ValueError):dependency(abilities=repeat("read"))
    with pytest.raises(ValueError):dependency(abilities="read")

@pytest.mark.parametrize("extra",[[("sec-fetch-site","same-origin"),("sec-fetch-site","cross-site")],
    [("x-csrf-token","a"),("x-csrf-token","b")],[("origin","https://example.test")]])
def test_duplicate_security_headers_precede_session(extra):
    dep,calls=dependency()
    with pytest.raises(HTTPException) as e:dep(request([("origin","https://example.test"),*extra]))
    assert e.value.status_code==403
    assert calls==[]

def test_bearer_does_not_require_browser_headers():
    dep,calls=dependency()
    assert dep(request([("authorization","Bearer token")]))=={"id":1}
    assert calls==["bearer"]

def test_async_policy_rejected():
    async def permit(*a):return True
    dep,_=dependency(authorize=permit)
    with pytest.raises(TypeError):dep(request([("authorization","Bearer token")]))
