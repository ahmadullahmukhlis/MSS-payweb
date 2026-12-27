import pytest
from pyweb.http_response_body_policy import *

@pytest.mark.parametrize("method,status,length",[("GET",200,"3"),("HEAD",200,"3"),("GET",204,None),("GET",205,"0"),("GET",304,None),("CONNECT",200,None)])
def test_sanitized(method,status,length):
    r=body_sanitized_response(method,status,b"abc")
    assert r.headers.get("content-length")==length
    assert r.body==(b"abc" if method=="GET" and status==200 else b"")

def test_json():
    r=body_json_response("GET",200,{"a":1})
    assert r.body==b'{"a":1}' and r.headers["content-type"]=="application/json"
def test_json_head():
    r=body_json_response("HEAD",200,{"a":1})
    assert r.body==b"" and r.headers["content-length"]=="7"
def test_empty():
    assert body_empty_response("GET",204).body==b""
def test_report():
    assert body_response_report("GET",body_sanitized_response("GET",200,b"a"))["actual_bytes"]==1
