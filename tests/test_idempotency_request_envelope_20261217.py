import pytest
from pyweb import http_idempotency_fingerprint as m
import hashlib

def test_validate_key():
    assert m.validate_key("order:1")=="order:1"

def test_validate_digest():
    with pytest.raises(ValueError):
        m.validate_digest("invalid")

def test_matches_fingerprint():
    assert m.matches_fingerprint("a"*64,"a"*64)

def test_scoped_key():
    assert m.scoped_key("a","x")!=m.scoped_key("b","x")

def test_body_digest():
    assert m.body_digest(b"hello")==hashlib.sha256(b"hello").hexdigest()

def test_binary_fingerprint():
    assert m.binary_fingerprint("POST","/x",b"a",principal="p")!=m.binary_fingerprint("POST","/x",b"b",principal="p")

def test_query_fingerprint():
    assert m.query_fingerprint("POST","/x",{},principal="p",query=[("x","1"),("x","2")])!=m.query_fingerprint("POST","/x",{},principal="p",query=[("x","2"),("x","1")])

def test_request_envelope():
    assert set(m.request_envelope("POST","/x",{},principal="p",key="k"))=={"key","fingerprint"}

def test_compare_envelopes():
    a=m.request_envelope("POST","/x",{},principal="p",key="k");b=m.request_envelope("POST","/x",{"a":1},principal="p",key="k");assert m.compare_envelopes(a,b)=="conflict"

def test_require_single_key():
    with pytest.raises(ValueError):
        m.require_single_key(["a","b"])
