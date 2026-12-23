import pytest
from fastapi import FastAPI
from pyweb import core_route_registration_audit as m
def app():
    a=FastAPI()
    @a.get('/items/{key}')
    def show(key:str):return key
    @a.get('/items/new')
    def create():return 'new'
    return a

def test_route_shape():
    assert m.route_shape('/a/{id:int}')=='/a/{int}'

def test_route_shape_conflicts():
    assert m.route_shape_conflicts(app())=={}

def test_route_static_shadows():
    assert m.route_static_shadows(app())[0]['by']=='show'

def test_route_operation_ids():
    assert len(m.route_operation_ids(app()))==2

def test_route_operation_conflicts():
    assert m.route_operation_conflicts(app())=={}

def test_route_schema_methods():
    assert ('GET','/items/new') in m.route_schema_methods(app())

def test_route_require_operations():
    with pytest.raises(ValueError):m.route_require_operations(app(),[('POST','/items/new')])

def test_route_openapi_changes():
    assert m.route_openapi_changes(app(),app())=={'added':(),'removed':()}

def test_route_startup_report():
    assert m.route_startup_report(app())['shadows']

def test_require_route_startup():
    with pytest.raises(RuntimeError):m.require_route_startup(app())
