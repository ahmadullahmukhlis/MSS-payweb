import pytest
from pyweb import deployment_static_route_contract as m
from fastapi import FastAPI
def app():
    a=FastAPI()
    @a.get("/items",name="items",include_in_schema=False)
    def items():return []
    return a
def spec():return [{"method":"GET","path":"/items","name":"items","in_schema":False}]

def test_validate_route_spec():
    with pytest.raises(ValueError):m.validate_route_spec({"method":"GET"})

def test_validate_route_specs():
    with pytest.raises(ValueError):m.validate_route_specs(spec()*2)

def test_route_metadata():
    assert m.route_metadata(app())==tuple(spec())

def test_duplicate_registrations():
    assert m.duplicate_registrations(spec()*2)==(("GET","/items"),)

def test_route_contract_report():
    assert m.route_contract_report(app(),spec())["ready"]

def test_require_route_metadata():
    with pytest.raises(RuntimeError):m.require_route_metadata(app(),[{**spec()[0],"name":"wrong"}])

def test_schema_routes():
    assert m.schema_routes(app())==()

def test_route_metadata_changes():
    assert m.route_metadata_changes(FastAPI(),app())["added"]==(("GET","/items"),)

def test_require_absent_routes():
    with pytest.raises(RuntimeError):m.require_absent_routes(app(),["/items"])

def test_MetadataRouteGuard():
    m.MetadataRouteGuard(spec()).boot(app())
