import pytest
from pyweb import security_cookie_duplicate_guard as m
from starlette.requests import Request
import asyncio
def req(*values):return Request({"type":"http","headers":[(b"cookie",v.encode()) for v in values]})

def test_validate_names():
    with pytest.raises(ValueError):m.validate_names(["a=b"])

def test_cookie_entries():
    with pytest.raises(ValueError):m.cookie_entries(["a =x"])

def test_cookie_counts():
    assert m.cookie_counts([("a","x"),("a","y")],["a"])=={"a":2}

def test_duplicate_cookies():
    assert m.duplicate_cookies([("a","x"),("a","y")],["a"])==("a",)

def test_protected_value():
    with pytest.raises(ValueError):m.protected_value('"abc"')

def test_protected_cookies():
    assert m.protected_cookies(["a=x; b=y"],["a"])=={"a":"x"}

def test_require_cookies():
    with pytest.raises(ValueError):m.require_cookies([],["a"])

def test_cookie_report():
    assert m.cookie_report(["a=secret"],["a"])=={"present":("a",),"duplicates":(),"entries":1}

def test_strict_cookie_guard():
    with pytest.raises(m.HTTPException):asyncio.run(m.strict_cookie_guard("a")(req("a=x","a=y")))

def test_read_protected_cookie():
    assert m.read_protected_cookie(req("a=x"),"a")=="x"
