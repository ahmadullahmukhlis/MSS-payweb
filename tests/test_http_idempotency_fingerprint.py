import pytest
from pyweb.http_idempotency_fingerprint import fingerprint

def test_canonical():
    f=lambda body,principal="a": fingerprint("post","/orders",body,principal=principal)
    assert f({"b":2,"a":1})==f({"a":1,"b":2})
    assert f({"a":1})!=f({"a":1},"b")
    assert f({"a":1})!=f({"a":2})

def test_invalid():
    with pytest.raises(ValueError): fingerprint("GET","/x",{},principal="a")
