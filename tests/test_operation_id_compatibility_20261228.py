import pytest
from types import SimpleNamespace as N
from itertools import repeat
from pyweb import frontend_api_operation_id_audit as m

def app(paths):return N(openapi=lambda:{"paths":paths})

def test_report_uses_one_schema_snapshot():
    calls=[]
    def schema():
        calls.append(1)
        return {"paths":{"/a":{"get":{"operationId":"a"}}}}
    assert m.operation_report(N(openapi=schema),required=["a"])=={"count":1,"duplicates":{},"invalid":(),"missing":()}
    assert calls==[1]

def test_invalid_tag_inventory():
    for tags in ("abc",[None],[" "],["x"]*101):
        with pytest.raises(ValueError):m.operation_inventory(app({"/a":{"get":{"operationId":"a","tags":tags}}}))

def test_path_and_required_budgets():
    with pytest.raises(ValueError):m.operation_inventory(app({"/a":{},"/b":{}}),maximum=1)
    for required in ("a",{"a":1},repeat("a")):
        with pytest.raises(ValueError):m.missing_operation_ids(app({}),required)

def test_detect_method_and_path_changes():
    a=app({"/a":{"get":{"operationId":"a"}}})
    b=app({"/b":{"post":{"operationId":"a"}}})
    assert m.operation_location_changes(a,b)["moved"]=={"a":{"previous":("GET","/a"),"current":("POST","/b")}}
    with pytest.raises(ValueError):m.require_operation_compatibility(a,b)

def test_compatibility_allows_additions():
    a=app({"/a":{"get":{"operationId":"a"}}})
    b=app({"/a":{"get":{"operationId":"a"}},"/b":{"get":{"operationId":"b"}}})
    assert m.require_operation_compatibility(a,b)["added"]==("b",)

def test_duplicate_locations_are_ambiguous():
    a=app({"/a":{"get":{"operationId":"a"},"post":{"operationId":"a"}}})
    with pytest.raises(ValueError):m.operation_location_changes(a,a)
