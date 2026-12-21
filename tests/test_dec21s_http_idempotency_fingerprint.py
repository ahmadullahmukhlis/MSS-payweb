import pytest
from fastapi import HTTPException
from starlette.requests import Request
from starlette.responses import Response
from pyweb import http_idempotency_fingerprint as i
def env(body=1): return i.request_envelope("POST","/x",body,principal="u",key="a")
def test_scope(): assert i.idempotency_key_from_scope({"headers":[(b"idempotency-key",b"a")]})=="a"
def test_header(): assert i.idempotency_key_header("a")=={"Idempotency-Key":"a"}
def test_new(): assert i.validate_key(i.idempotency_new_key())
def test_validate(): assert i.envelope_validate(env())==env()
def test_query(): assert i.envelope_with_query("POST","/x",1,principal="u",key="a",query=[("a","b")])!=env()
def test_binary(): assert i.envelope_binary("POST","/x",b"x",principal="u",key="a")!=env()
def test_decision(): assert i.envelope_decision(None,env())=="new"
def test_replay():
    assert i.envelope_require_replay(env(),env())
    with pytest.raises(HTTPException) as e: i.envelope_require_replay(env(),env(2))
    assert e.value.status_code==409
def test_request():
    req=Request({"type":"http","method":"POST","scheme":"http","path":"/x","headers":[(b"idempotency-key",b"a")],"query_string":b"x=1","server":("localhost",80)})
    assert i.envelope_from_request(req,1,principal="u")==i.envelope_with_query("POST","/x",1,principal="u",key="a",query=[("x","1")])
def test_replay_headers(): assert i.idempotency_replay_headers(Response(),replayed=True).headers["idempotency-replayed"]=="true"
