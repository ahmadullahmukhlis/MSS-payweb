from pyweb import route_inventory as m
import pytest
from fastapi import FastAPI

@pytest.fixture
def db():
    app=FastAPI(openapi_url=None,docs_url=None,redoc_url=None)
    app.add_api_route('/items',lambda: {},methods=['GET'],name='items.index',tags=['items'])
    app.add_api_route('/items',lambda: {},methods=['POST'],name='items.store',tags=['items'])
    app.add_api_route('/items/{id}',lambda: {},methods=['GET'],name='same')
    app.add_api_route('/other',lambda: {},methods=['GET'],name='same')
    @app.websocket('/socket')
    async def socket(ws): pass
    return app


def test_routes_named_prefix(db):
    assert len(m.routes_named_prefix(db,'items.')) == 2

def test_routes_with_tag(db):
    assert m.routes_with_tag(db,'items') == (('GET','/items'),('POST','/items'))

def test_route_parameter_names(db):
    assert m.route_parameter_names('/items/{id:int}/{slug}') == ('id','slug')

def test_route_parameter_inventory(db):
    assert m.route_parameter_inventory(db)['/items/{id}'] == ('id',)

def test_route_name_conflicts(db):
    assert 'same' in m.route_name_conflicts(db)

def test_path_method_matrix(db):
    assert m.path_method_matrix(db)['/items'] == ('GET','POST')

def test_websocket_paths(db):
    assert m.websocket_paths(db) == ('/socket',)

def test_routes_excluding_methods(db):
    assert all('GET' not in row[0].split(',') for row in m.routes_excluding_methods(db,['GET']))

def test_direct_route_conflicts(db):
    assert m.direct_route_conflicts(db) == ()

def test_route_summary(db):
    assert m.route_summary(db)['dynamic'] == 1
