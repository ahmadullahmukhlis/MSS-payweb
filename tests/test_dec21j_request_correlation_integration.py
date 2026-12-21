from types import SimpleNamespace
from fastapi import FastAPI
from starlette.responses import Response
from starlette.testclient import TestClient
from starlette.requests import Request

def _middleware(factory):
    app=FastAPI()
    @app.get('/')
    def route(request:Request): return {'id':request.state.request_id}
    with TestClient(factory(app,trust_inbound=True)) as client:
        response=client.get('/',headers={'X-Request-ID':'abc'})
        return response.json()['id'],response.headers['X-Request-ID']

from pyweb.http_request_id_policy import request_id_header, request_id_from_scope, current_request_id, request_id_response, request_id_headers, request_id_log_context, request_id_message, request_id_scope, correlation_middleware, install_request_correlation

def test_request_id_header():
    assert request_id_header(['abc'],trust=True)=='abc'


def test_request_id_from_scope():
    assert request_id_from_scope({'headers':[(b'x-request-id',b'abc')]},trust=True)=='abc'


def test_current_request_id():
    assert current_request_id(SimpleNamespace(state=SimpleNamespace(request_id='abc')))=='abc'


def test_request_id_response():
    assert request_id_response(Response(),'abc').headers['x-request-id']=='abc'


def test_request_id_headers():
    assert request_id_headers('abc',{'x-request-id':'old'})=={'X-Request-ID':'abc'}


def test_request_id_log_context():
    assert request_id_log_context(SimpleNamespace(state=SimpleNamespace(request_id='abc')),{'event':'read'})=={'event':'read','request_id':'abc'}


def test_request_id_message():
    assert request_id_message({'type':'http.response.start','headers':[(b'x-request-id',b'old')]},'abc')['headers']==[(b'x-request-id',b'abc')]


def test_request_id_scope():
    assert request_id_scope({'state':{'x':1}},'abc')['state']=={'x':1,'request_id':'abc'}


def test_correlation_middleware():
    assert _middleware(correlation_middleware)==('abc','abc')


def test_install_request_correlation():
    assert install_request_correlation(FastAPI()).user_middleware[0].cls is correlation_middleware
