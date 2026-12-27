from types import SimpleNamespace
import pytest
from fastapi import HTTPException
from starlette.requests import Request
from pyweb.inertia_extras import SessionInertia

class Flash:
    sessions = SimpleNamespace(cookie="session")
    def __init__(self): self.calls = 0
    def pull_if(self, *args): self.calls += 1
    def put(self, *args): self.calls += 1

def request(*headers):
    return Request({"type":"http","method":"GET","path":"/","query_string":b"",
                    "scheme":"http","server":("localhost",80),
                    "headers":[(b"cookie",b"session=x"), *headers]})

@pytest.mark.parametrize("headers", [
    [(b"x-inertia",b"true"),(b"x-inertia",b"true")],
    [(b"x-inertia",b"true"),(b"x-inertia-version",b"old")],
    [(b"sec-purpose",b"prefetch")],
    [(b"purpose",b"prefetch")],
])
def test_flash_not_consumed(headers):
    flash = Flash()
    SessionInertia(flash).render(request(*headers), "Home")
    assert flash.calls == 0

def test_duplicate_bag_rejected_before_write():
    flash = Flash()
    with pytest.raises(HTTPException):
        SessionInertia(flash,bags=("login",)).invalid(
            request((b"x-inertia-error-bag",b"login"),(b"x-inertia-error-bag",b"login")),
            "/", {"email":"Required"})
    assert flash.calls == 0
