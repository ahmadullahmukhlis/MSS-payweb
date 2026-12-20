import pytest
from pyweb import security_duplicate_content_type as m
from fastapi import FastAPI
from fastapi.testclient import TestClient

def test_content_type_values():
    assert m.content_type_values([(b"Content-Type",b"application/json")])==(b"application/json",)

def test_parse_media_type():
    assert m.parse_media_type(b'Application/JSON; charset="utf-8"')=={"media":"application/json","parameters":{"charset":"utf-8"}}

def test_unique_media_type():
    with pytest.raises(ValueError):m.unique_media_type([(b"content-type",b"a/b"),(b"content-type",b"a/b")])

def test_validate_allowed():
    with pytest.raises(ValueError):m.validate_allowed(["application/*"])

def test_media_status():
    assert m.media_status([(b"content-type",b"text/plain")],["application/json"])==415

def test_json_media_status():
    assert m.json_media_status([(b"content-type",b"application/json; charset=latin1")])==415

def test_media_rejection():
    assert m.media_rejection(415).headers["cache-control"]=="no-store"

def test_StrictContentType():
    a=FastAPI();a.add_middleware(m.StrictContentType,allowed=["application/json"]);assert TestClient(a).post("/").status_code==415

def test_media_dependency():
    a=FastAPI()
    from fastapi import Depends
    @a.post("/",dependencies=[Depends(m.media_dependency(["application/json"]))])
    def endpoint():return {}
    assert TestClient(a).post("/",json={}).status_code==200

def test_media_report():
    assert m.media_report([],["application/json"])=={"accepted":False,"status":415,"present":False}
