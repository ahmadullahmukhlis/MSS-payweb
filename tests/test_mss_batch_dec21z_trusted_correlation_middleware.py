from pyweb import http_request_id_policy as m
import asyncio
import pytest
scope={'type':'http','headers':[(b'x-request-id',b'upstream')],'state':{}}


def test_request_id_valid():
    assert not m.request_id_valid('bad id')

def test_request_id_scope_value():
    assert m.request_id_scope_value(m.request_id_scope(scope,'local'))=='local'

def test_request_id_inbound_values():
    assert m.request_id_inbound_values(scope)==('upstream',)

def test_request_id_select():
    assert m.request_id_select(scope,authorize=lambda s:True)=={'id':'upstream','source':'trusted'}

def test_request_id_context():
    assert m.request_id_context(m.request_id_scope(scope,'local'),{'method':'GET'})=={'method':'GET','request_id':'local'}

def test_request_id_trusted_middleware():
    assert _middleware(lambda s:True)['headers']==[(b'x-request-id',b'upstream')]

def test_request_id_install_trusted():
    assert _install()

def test_request_id_response_value():
    assert _response()=='local'

def test_request_id_require_response():
    assert _require()=='local'

def test_request_id_header_consistency():
    assert _consistent()

def _middleware(authorize):
    async def run():
        messages=[]
        async def app(s,receive,send):
            assert s['state']['request_id_source']=='trusted'
            await send({'type':'http.response.start','status':200,'headers':[(b'x-request-id',b'wrong')]})
        async def send(value): messages.append(value)
        await m.request_id_trusted_middleware(app,authorize=authorize)(scope,None,send)
        assert scope['state']=={}
        return messages[0]
    return asyncio.run(run())
def _install():
    from fastapi import FastAPI
    app=FastAPI();return m.request_id_install_trusted(app) is app
def _response():
    from starlette.responses import Response
    return m.request_id_response_value(m.request_id_response(Response(),'local'))
def _require():
    from starlette.responses import Response
    return m.request_id_require_response(m.request_id_response(Response(),'local'),'local')
def _consistent():
    from starlette.responses import Response
    return m.request_id_header_consistency(m.request_id_scope(scope,'local'),m.request_id_response(Response(),'local'))
