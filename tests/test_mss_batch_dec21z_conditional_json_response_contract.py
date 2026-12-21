from pyweb import http_conditional_response_cache as m
import pytest
data={'id':1}
tag=m.conditional_json(data).headers['etag']

def test_canonical_json_bytes():
    assert m.canonical_json_bytes(data)==b'{"id":1}'

def test_json_etag():
    assert m.json_etag(data)==tag

def test_parse_if_none_match():
    assert m.parse_if_none_match('"a,b", W/"c"')==('"a,b"','W/"c"')

def test_weak_tag_match():
    assert m.weak_tag_match('W/"a"','"a"')

def test_if_none_match_matches():
    assert m.if_none_match_matches(tag,tag)

def test_conditional_json_plan():
    assert m.conditional_json_plan(data,tag)['status']==304

def test_conditional_json_headers():
    assert m.conditional_json_headers(data,method='HEAD')['Content-Length']=='8'

def test_conditional_json_response():
    assert m.conditional_json_response(data,method='HEAD').body==b''

def test_conditional_header_inventory():
    assert m.conditional_header_inventory(['"a"','"b"'])=='"a","b"'

def test_conditional_json_request():
    assert _request().status_code==304

def _request():
    from starlette.requests import Request
    request=Request({'type':'http','method':'GET','headers':[(b'if-none-match',tag.encode())]})
    return m.conditional_json_request(request,data)
def test_malformed_tag():
    with pytest.raises(ValueError): m.parse_if_none_match('"a",')
