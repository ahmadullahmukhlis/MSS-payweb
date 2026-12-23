import pytest
from pyweb import http_sse_client as m

def test_sse_limits():
    with pytest.raises(ValueError):m.sse_limits(max_events=0)

def test_sse_lines():
    assert list(m.sse_lines([b'abc\r',b'\ndef\n']))==['abc','def']

def test_sse_field():
    assert m.sse_field('data: hello')==('data','hello')

def test_sse_events():
    assert list(m.sse_events([b'id: 5\ndata: one\ndata: two\n\n']))==[{'event':'message','id':'5','data':'one\ntwo','retry':None}]

def test_sse_json():
    assert m.sse_json({'data':'{"x":1}'})=={'x':1}

def test_sse_json_events():
    assert list(m.sse_json_events([b'data: {"x":1}\n\n']))[0]['data']=={'x':1}

def test_sse_cursor():
    with pytest.raises(ValueError):m.sse_cursor('a\n')

def test_sse_request_headers():
    assert m.sse_request_headers('5')['Last-Event-ID']=='5'

def test_sse_validate_response():
    import httpx
    assert m.sse_validate_response(httpx.Response(200,headers={'content-type':'text/event-stream'})).status_code==200

def test_sse_subscribe():
    import httpx
    from pyweb.http_client_origin_policy import OriginPolicy
    with httpx.Client(transport=httpx.MockTransport(lambda r:httpx.Response(200,headers={'content-type':'text/event-stream'},content=b'data: ok\n\n'))) as c:assert list(m.sse_subscribe(c,OriginPolicy(['https://example.test']),'https://example.test/events'))[0]['data']=='ok'
