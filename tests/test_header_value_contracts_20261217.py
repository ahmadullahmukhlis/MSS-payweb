import pytest
from pyweb import http_structured_request_headers as m
import asyncio
from starlette.requests import Request

def request(name,value):
    return Request({"type":"http","headers":[(name.lower().encode(),value.encode())]})

def invoke(dependency,name,value):
    return asyncio.run(dependency(request(name,value)))

def test_optional_header():
    assert asyncio.run(m.optional_header("X-Test")(Request({"type":"http","headers":[]}))) is None

def test_integer_header():
    assert invoke(m.integer_header("X-N"),"X-N","10")==10

def test_boolean_header():
    assert invoke(m.boolean_header("X-B"),"X-B","false") is False

def test_choice_header():
    assert invoke(m.choice_header("X-C",["a"]),"X-C","a")=="a"

def test_uuid_header():
    assert str(invoke(m.uuid_header("X-ID"),"X-ID","12345678-1234-1234-1234-123456789abc"))=="12345678-1234-1234-1234-123456789abc"

def test_token_header():
    assert invoke(m.token_header("X-Token"),"X-Token","abc-123")=="abc-123"

def test_csv_header():
    assert invoke(m.csv_header("X-List"),"X-List","a, b")==("a","b")

def test_json_object_header():
    assert invoke(m.json_object_header("X-JSON"),"X-JSON",'{"a":1}')=={"a":1}

def test_sha256_header():
    assert invoke(m.sha256_header("X-Digest"),"X-Digest","a"*64)=="a"*64

def test_bounded_ascii_header():
    with pytest.raises(m.HTTPException):
        invoke(m.bounded_ascii_header("X-Test"),"X-Test","a\x7f")
