import pytest
from pyweb import security_fetch_metadata_guard as m
from starlette.requests import Request
import asyncio
def req(method="POST",sites=()):return Request({"type":"http","method":method,"headers":[(b"sec-fetch-site",v.encode()) for v in sites]})

def test_validate_sites():
    with pytest.raises(ValueError):m.validate_sites(["cross-site"])

def test_safe_method():
    assert not m.safe_method("POST")

def test_fetch_site():
    with pytest.raises(ValueError):m.fetch_site([(b"sec-fetch-site",b"same-origin"),(b"sec-fetch-site",b"same-origin")])

def test_fetch_decision():
    assert not m.fetch_decision("POST",[])["allowed"]

def test_require_fetch():
    with pytest.raises(m.HTTPException):m.require_fetch("POST",[(b"sec-fetch-site",b"cross-site")])

def test_strict_fetch_guard():
    assert asyncio.run(m.strict_fetch_guard()(req(sites=["same-origin"]))) is None

def test_fetch_mode():
    assert m.fetch_mode([(b"sec-fetch-mode",b"cors")])=="cors"

def test_require_fetch_modes():
    with pytest.raises(m.HTTPException):m.require_fetch_modes([],["cors"])

def test_strict_fetch_mode_guard():
    with pytest.raises(m.HTTPException):asyncio.run(m.strict_fetch_mode_guard()(req(sites=["same-origin"])))

def test_fetch_policy_report():
    assert m.fetch_policy_report()["sites"]==("same-origin",)
