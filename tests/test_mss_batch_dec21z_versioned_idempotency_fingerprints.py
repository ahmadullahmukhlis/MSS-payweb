from pyweb import http_idempotency_fingerprint as m
import pytest
p={'principal':'user-1','key':'request-1'}


def test_fingerprint_v2():
    assert len(m.fingerprint_v2('POST','/x',1,principal='a'))==64

def test_binary_fingerprint_v2():
    assert len(m.binary_fingerprint_v2('POST','/x',b'a',principal='a'))==64

def test_scoped_key_v2():
    assert m.scoped_key_v2('a','key').startswith('idempotency:v2:')

def test_envelope_v2():
    assert m.envelope_v2('POST','/x',{},**p)['key']==m.scoped_key_v2('user-1','request-1')

def test_envelope_binary_v2():
    assert m.envelope_binary_v2('POST','/x',b'a',**p)['key']==m.envelope_v2('POST','/x',{},**p)['key']

def test_envelope_validate_v2():
    assert m.envelope_validate_v2(m.envelope_v2('POST','/x',{},**p))==m.envelope_v2('POST','/x',{},**p)

def test_envelope_decision_v2():
    assert m.envelope_decision_v2(None,m.envelope_v2('POST','/x',{},**p))=='new'

def test_envelope_require_replay_v2():
    assert not m.envelope_require_replay_v2(None,m.envelope_v2('POST','/x',{},**p))

def test_scope_query_string():
    assert m.scope_query_string({'query_string':b'a=1&a=2'})=='a=1&a=2'

def test_envelope_from_request_v2():
    assert _request()==m.envelope_v2('POST','/x',{},**p,query='a=1')

def _request():
    from starlette.requests import Request
    req=Request({'type':'http','method':'POST','path':'/x','raw_path':b'/x','headers':[(b'idempotency-key',b'request-1')],'query_string':b'a=1'})
    return m.envelope_from_request_v2(req,{},principal='user-1')
def test_binary_json_separation():
    body=b'a'
    assert m.binary_fingerprint_v2('POST','/x',body,principal='a')!=m.fingerprint_v2('POST','/x',{'sha256':m.body_digest(body),'media_type':'application/octet-stream'},principal='a')
