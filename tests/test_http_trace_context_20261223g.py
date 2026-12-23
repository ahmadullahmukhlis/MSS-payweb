import pytest
from pyweb import http_trace_context as m
T='00-'+'a'*32+'-'+'b'*16+'-01'

def test_trace_parse():
    assert m.trace_parse(T).flags==1

def test_trace_format():
    assert m.trace_format(m.trace_parse(T))==T

def test_trace_root():
    assert len(m.trace_root().trace_id)==32

def test_trace_child():
    p=m.trace_parse(T);c=m.trace_child(p);assert c.trace_id==p.trace_id and c.parent_id==p.span_id and c.span_id!=p.span_id

def test_trace_from_headers():
    assert m.trace_from_headers([(b'traceparent',T.encode())],trust_incoming=True).trace_id=='a'*32

def test_trace_scope():
    with m.trace_scope(m.trace_parse(T)):assert m._current.get().trace_id=='a'*32
    assert m._current.get() is None

def test_current_trace():
    assert m.current_trace() is None

def test_trace_outbound_headers():
    with m.trace_scope(m.trace_parse(T)):assert m.trace_parse(m.trace_outbound_headers()['traceparent']).trace_id=='a'*32

def test_trace_middleware():
    from fastapi import FastAPI
    from fastapi.testclient import TestClient
    app=FastAPI()
    @app.get('/')
    async def index():return {'trace':m.current_trace().trace_id}
    with TestClient(m.trace_middleware(app,trust_incoming=True)) as c:assert c.get('/',headers={'traceparent':T}).json()['trace']=='a'*32

def test_trace_log_fields():
    with m.trace_scope(m.trace_parse(T)):assert m.trace_log_fields()['sampled'] is True
