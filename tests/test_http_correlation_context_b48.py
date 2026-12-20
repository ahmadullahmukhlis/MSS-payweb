import pytest
import asyncio
from pyweb.http_correlation_context import CorrelationMiddleware,request_id
def run(headers=(),**kw):
    seen=[];messages=[]
    async def app(scope,receive,send):
        seen.append(request_id.get())
        await send({'type':'http.response.start','status':200,'headers':[(b'x-request-id',b'old')]})
    async def send(m):messages.append(m)
    asyncio.run(CorrelationMiddleware(app,**kw)({'type':'http','headers':headers},None,send))
    return seen[0],messages[0]['headers']

def test_generated():
    assert len(run()[0])==32

def test_default_untrusted():
    assert run([(b'x-request-id',b'client')])[0]!='client'

def test_trusted():
    assert run([(b'x-request-id',b'client')],trust_incoming=True)[0]=='client'

def test_duplicate():
    assert run([(b'x-request-id',b'a'),(b'x-request-id',b'b')],trust_incoming=True)[0] not in ('a','b')

def test_malformed():
    assert run([(b'x-request-id',b'a b')],trust_incoming=True)[0]!='a b'

def test_case():
    assert run([(b'X-Request-ID',b'a')],trust_incoming=True)[0]=='a'

def test_replace_response():
    v,h=run();assert h==[(b'x-request-id',v.encode())]

def test_custom():
    v,h=run([(b'x-trace-id',b'abc')],trust_incoming=True,header='X-Trace-ID');assert v=='abc' and (b'x-trace-id',b'abc') in h

def test_context_restore():
    token=request_id.set('outer')
    try:
        run();assert request_id.get()=='outer'
    finally:request_id.reset(token)

def test_invalid_policy():
    with pytest.raises(ValueError):CorrelationMiddleware(lambda *a:None,trust_incoming='yes')
