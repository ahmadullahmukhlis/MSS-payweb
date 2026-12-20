import pytest
from pyweb import security_duplicate_authorization_header as m
import asyncio

def test_authorization_values():
    assert m.authorization_values([(b"Authorization",b"x")])==(b"x",)

def test_unique_authorization():
    with pytest.raises(ValueError):m.unique_authorization([(b"authorization",b"x"),(b"authorization",b"y")])

def test_parse_bearer():
    assert m.parse_bearer(b"Bearer abc.def")=="abc.def"

def test_bearer_token():
    assert m.bearer_token([]) is None

def test_require_bearer():
    with pytest.raises(ValueError):m.require_bearer([])

def test_bearer_report():
    assert m.bearer_report([(b"authorization",b"Bearer secret")])=={"present":True,"valid":True}

def test_bearer_status():
    assert m.bearer_status([],required=True)==401

def test_bearer_rejection():
    assert m.bearer_rejection(401).headers["www-authenticate"]=="Bearer"

def test_StrictBearerHeader():
    from fastapi import FastAPI
    from fastapi.testclient import TestClient
    a=FastAPI();a.add_middleware(m.StrictBearerHeader,required=True);assert TestClient(a).get("/").status_code==401

def test_install_bearer_header():
    from fastapi import FastAPI
    a=FastAPI();assert m.install_bearer_header(a) is a
