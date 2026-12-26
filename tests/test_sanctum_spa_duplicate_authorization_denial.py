from types import SimpleNamespace
from starlette.requests import Request
from fastapi import HTTPException
from pyweb.sanctum_spa import stateful_dependency
import pytest

def test_duplicate_authorization():
    def deny(*args):pytest.fail("Ambiguous credentials must not reach authentication")
    tokens=SimpleNamespace(require=lambda *args:deny)
    auth=SimpleNamespace(sessions=SimpleNamespace(current=deny))
    dep=stateful_dependency(auth,tokens,origins=["https://example.org"],abilities=["read"],authorize=deny)
    request=Request({"type":"http","method":"GET","headers":[(b"authorization",b"Bearer first"),(b"authorization",b"Bearer second")]})
    with pytest.raises(HTTPException) as exc:dep(request)
    assert exc.value.status_code==401
    assert exc.value.headers["Cache-Control"]=="no-store"
