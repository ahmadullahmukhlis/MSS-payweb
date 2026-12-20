import pytest
from pyweb import security_route_method_audit as m
from fastapi import FastAPI
def app():
    a=FastAPI()
    @a.get("/items")
    def read():return []
    @a.post("/items")
    def write():return {}
    return a

def test_method_inventory():
    assert m.method_inventory(app())=={"/items":("GET","POST")}

def test_validate_approved():
    with pytest.raises(ValueError):m.validate_approved({"/items":["*"]})

def test_write_routes():
    assert m.write_routes(app())==(("/items","POST"),)

def test_missing_approved():
    assert m.missing_approved(app(),{"/items":["DELETE"]})==(("/items","DELETE"),)

def test_exact_method_diff():
    assert m.exact_method_diff(app(),{"/items":["GET"]})["unexpected"]==(("/items","POST"),)

def test_duplicate_methods():
    a=app();a.add_api_route("/items",lambda:None,methods=["GET"]);assert m.duplicate_methods(a)==(("/items","GET"),)

def test_method_changes():
    assert len(m.method_changes(FastAPI(),app())["added"])==2

def test_method_report():
    assert m.method_report(app(),{})["unapproved_writes"]==(("/items","POST"),)

def test_require_write_policy():
    with pytest.raises(ValueError):m.require_write_policy(app(),{})

def test_require_exact_methods():
    assert m.require_exact_methods(app(),{"/items":["GET","POST"]})=={"missing":(),"unexpected":()}
