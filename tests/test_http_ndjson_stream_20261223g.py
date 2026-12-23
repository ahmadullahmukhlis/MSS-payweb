import asyncio
import pytest
from pyweb import http_ndjson_stream as m

def test_ndjson_limits():
    with pytest.raises(ValueError):m.ndjson_limits(max_line=0)

def test_ndjson_decode():
    with pytest.raises(ValueError):m.ndjson_decode(b'{"x":1,"x":2}')

def test_ndjson_encode():
    assert m.ndjson_encode({'x':1})==b'{"x":1}\n'

def test_ndjson_records():
    assert list(m.ndjson_records([b'{"a":',b'1}\n{"b":2}']))==[{'a':1},{'b':2}]

def test_ndjson_collect():
    with pytest.raises(ValueError):m.ndjson_collect([b'{}\n{}'],max_records=1)

def test_ndjson_lines():
    assert b''.join(m.ndjson_lines([{'x':1}]))==b'{"x":1}\n'

def test_ndjson_response():
    assert m.ndjson_response([{}]).media_type=='application/x-ndjson'

def test_ndjson_content_type():
    from starlette.datastructures import Headers
    assert m.ndjson_content_type(Headers({'content-type':'application/x-ndjson'}))

def test_ndjson_request():
    from starlette.requests import Request
    async def receive():return {'type':'http.request','body':b'{"a":1}\n','more_body':False}
    r=Request({'type':'http','headers':[(b'content-type',b'application/x-ndjson')]},receive);assert asyncio.run(m.ndjson_request(r))==({'a':1},)

def test_ndjson_validate_batch():
    assert m.ndjson_validate_batch([{'x':1}],lambda row:row['x'])==(1,)
