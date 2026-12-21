from fastapi import FastAPI
from starlette.testclient import TestClient
def _header_test(factory):
    app=FastAPI()
    @app.get('/')
    def route():return {}
    with TestClient(factory(app,singleton=[b'x-test'])) as c:return c.get('/',headers=[('x-test','a'),('x-test','b')]).status_code

from pyweb.security_request_header_count_limit import header_syntax, header_schema_names, header_schema_parse, header_schema_values, header_schema_status, header_schema_dependency, header_schema_middleware, header_schema_public_report, header_schema_project, header_schema_factory

def test_header_syntax():
    assert header_syntax(b'X-Test',b'ok')==(b'x-test',b'ok')


def test_header_schema_names():
    assert header_schema_names([b'X-Test'])==frozenset({b'x-test'})


def test_header_schema_parse():
    assert header_schema_parse([(b'X-Test',b'ok')],required=[b'x-test'])==( (b'x-test',b'ok'),)


def test_header_schema_values():
    assert header_schema_values([(b'x',b'a'),(b'x',b'b')])=={b'x':(b'a',b'b')}


def test_header_schema_status():
    assert header_schema_status([(b'x',b'a'),(b'x',b'b')],singleton=[b'x'])==400


def test_header_schema_dependency():
    assert callable(header_schema_dependency(singleton=[b'x']))


def test_header_schema_middleware():
    assert _header_test(header_schema_middleware)==400


def test_header_schema_public_report():
    assert header_schema_public_report([(b'x',b'a')])['accepted']


def test_header_schema_project():
    assert header_schema_project([(b'x',b'a'),(b'y',b'b')],[b'x'])=={b'x':(b'a',)}


def test_header_schema_factory():
    assert header_schema_factory()( [(b'x',b'a')])=={b'x':(b'a',)}
