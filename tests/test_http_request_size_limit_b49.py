import pytest
import asyncio
from pyweb.http_request_size_limit import RequestSizeLimit
def run(parts,headers=(),**kw):
    events=iter(parts);out=[];calls=[]
    async def receive():calls.append(1);return next(events)
    async def send(m):out.append(m)
    async def app(scope,receive,send):
        body=await receive()
        await send({'type':'http.response.start','status':200,'headers':[]})
        await send({'type':'http.response.body','body':body['body']})
    opts=dict(max_bytes=3);opts.update(kw)
    asyncio.run(RequestSizeLimit(app,**opts)({'type':'http','headers':headers},receive,send))
    return out,calls
def chunk(body,more=False):return {'type':'http.request','body':body,'more_body':more}

def test_exact():
    out,_=run([chunk(b'abc')]);assert out[0]['status']==200 and out[1]['body']==b'abc'

def test_split():
    out,_=run([chunk(b'a',True),chunk(b'bc')]);assert out[1]['body']==b'abc'

def test_overflow():
    assert run([chunk(b'abcd')])[0][0]['status']==413

def test_early_reject():
    out,calls=run([],[(b'content-length',b'4')]);assert out[0]['status']==413 and not calls

def test_valid_length():
    assert run([chunk(b'abc')],[(b'content-length',b'3')])[0][0]['status']==200

def test_length_mismatch():
    assert run([chunk(b'a')],[(b'content-length',b'2')])[0][0]['status']==400

def test_duplicate_length():
    assert run([],[(b'content-length',b'1')]*2)[0][0]['status']==400

def test_invalid_length():
    assert run([],[(b'content-length',b'-1')])[0][0]['status']==400

def test_chunk_budget():
    assert run([chunk(b'',True),chunk(b'')],max_chunks=1)[0][0]['status']==413

def test_disconnect():
    assert run([{'type':'http.disconnect'}])[0]==[]
