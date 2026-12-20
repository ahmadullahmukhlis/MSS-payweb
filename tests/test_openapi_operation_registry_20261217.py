import pytest
from pyweb import frontend_api_operation_id_audit as m
from types import SimpleNamespace
def app():
    return SimpleNamespace(openapi=lambda:{"paths":{"/a":{"get":{"operationId":"read_a","tags":["public"]}},"/b":{"post":{"operationId":"write_b"}}}})

def test_operation_inventory():
    assert len(m.operation_inventory(app()))==2

def test_operation_ids():
    assert m.operation_ids(app())==("read_a","write_b")

def test_operation_locations():
    assert m.operation_locations(app(),"read_a")==(("GET","/a"),)

def test_operations_by_tag():
    assert m.operations_by_tag(app(),"public")==("read_a",)

def test_operation_method_counts():
    assert m.operation_method_counts(app())=={"GET":1,"POST":1}

def test_invalid_operation_names():
    assert m.invalid_operation_names(app(),max_length=4)==("read_a","write_b")

def test_missing_operation_ids():
    assert m.missing_operation_ids(app(),["missing"])==("missing",)

def test_operation_id_changes():
    assert m.operation_id_changes(app(),app())=={"added":(),"removed":()}

def test_operation_report():
    assert m.operation_report(app())["count"]==2

def test_require_operation_policy():
    with pytest.raises(ValueError):m.require_operation_policy(app(),required=["missing"])
