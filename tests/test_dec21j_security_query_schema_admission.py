from fastapi import FastAPI
from starlette.testclient import TestClient
def _query_test(factory):
    app=FastAPI()
    @app.get('/')
    def route():return {}
    with TestClient(factory(app,['x'])) as c:return c.get('/?y=1').status_code

from pyweb.security_request_query_budget import query_key_policy, query_schema_parse, query_schema_values, query_schema_status, query_schema_report, query_schema_dependency, query_schema_middleware, query_schema_transform, query_schema_restrict, query_schema_factory

def test_query_key_policy():
    assert query_key_policy(['x'],required=['x'])[1]==frozenset({'x'})


def test_query_schema_parse():
    assert query_schema_parse(b'x=1',['x'])==( ('x','1'),)


def test_query_schema_values():
    assert query_schema_values(b'x=1&x=2',['x'],repeatable=['x'])=={'x':['1','2']}


def test_query_schema_status():
    assert query_schema_status(b'x=1',['y'])==400


def test_query_schema_report():
    assert query_schema_report(b'x=1',['x'])['accepted']


def test_query_schema_dependency():
    assert callable(query_schema_dependency(['x']))


def test_query_schema_middleware():
    assert _query_test(query_schema_middleware)==400


def test_query_schema_transform():
    assert query_schema_transform(b'x=1',['x'],{'x':int})=={'x':1}


def test_query_schema_restrict():
    assert query_schema_restrict(['x','y'],['x'])==('x',)


def test_query_schema_factory():
    assert query_schema_factory(['x'])(b'x=1')=={'x':'1'}
