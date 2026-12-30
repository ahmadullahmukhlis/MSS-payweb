from contextlib import contextmanager
from types import SimpleNamespace
import pytest
from fastapi import HTTPException
from starlette.requests import Request
from pyweb.auth_guards import TokenGuard


def request(*headers):
    return Request({"type":"http","headers":[(b"authorization",value.encode()) for value in headers]})


def test_bearer_failures_have_consistent_challenge_and_cache_policy():
    class DB:
        @contextmanager
        def transaction(self):
            yield SimpleNamespace(get=lambda *args:None)
    guard=TokenGuard(DB())
    assert guard.resolve(request()) is None
    for incoming in (request("Basic bad"),request("Bearer "+"x"*43,"Bearer "+"y"*43),request("Bearer "+"x"*43)):
        with pytest.raises(HTTPException) as error:
            guard.resolve(incoming)
        assert error.value.status_code==401
        assert error.value.headers=={"WWW-Authenticate":"Bearer","Cache-Control":"no-store"}
