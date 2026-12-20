import pytest
from pyweb import security_request_content_encoding_policy as m
from fastapi import FastAPI,Depends
from fastapi.testclient import TestClient

def test_encoding_values():
    assert m.encoding_values([(b"Content-Encoding",b"identity")])==(b"identity",)

def test_parse_encoding():
    with pytest.raises(ValueError):m.parse_encoding(b"gzip, identity")

def test_unique_encoding():
    with pytest.raises(ValueError):m.unique_encoding([(b"content-encoding",b"identity")]*2)

def test_identity_status():
    assert m.identity_status([(b"content-encoding",b"gzip")])==415

def test_identity_report():
    assert m.identity_report([])=={"accepted":True,"status":None,"explicit":False}

def test_encoding_rejection():
    assert m.encoding_rejection(415).headers["accept-encoding"]=="identity"

def test_require_identity():
    from fastapi import HTTPException
    with pytest.raises(HTTPException) as e:m.require_identity([(b"content-encoding",b"gzip")])
    assert e.value.status_code==415

def test_identity_dependency():
    a=FastAPI()
    @a.post("/",dependencies=[Depends(m.identity_dependency())])
    def endpoint():return {}
    assert TestClient(a).post("/",headers={"Content-Encoding":"gzip"}).status_code==415

def test_StrictIdentityEncoding():
    a=FastAPI();a.add_middleware(m.StrictIdentityEncoding)
    assert TestClient(a).post("/",headers={"Content-Encoding":"gzip"}).status_code==415

def test_install_identity_encoding():
    a=FastAPI();assert m.install_identity_encoding(a) is a
