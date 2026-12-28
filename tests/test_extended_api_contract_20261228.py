import pytest
from pyweb import frontend_api_contract_breaking_diff as m
def schema(op):return {"paths":{"/x":{"post":op}}}
def parameter(kind="string"):return {"in":"query","name":"q","schema":{"type":kind}}

def test_removed_parameter_and_type_change():
    a=schema({"parameters":[parameter(),{"in":"query","name":"extra"}]})
    b=schema({"parameters":[parameter("integer")]})
    report=m.extended_contract_report(a,b)
    assert report["removed_parameters"]=={("/x","post"):(("query","extra"),)}
    assert report["parameter_type_changes"]=={("/x","post"):(("query","q"),)}
    with pytest.raises(ValueError):m.require_extended_compatibility(a,b)

def test_request_media_removal():
    a=schema({"requestBody":{"content":{"application/json":{},"text/plain":{}}}})
    b=schema({"requestBody":{"content":{"application/json":{}}}})
    assert m.extended_contract_report(a,b)["removed_request_media"]=={("/x","post"):("text/plain",)}

def test_response_media_removal():
    a=schema({"responses":{"200":{"content":{"application/json":{},"text/plain":{}}}}})
    b=schema({"responses":{"200":{"content":{"application/json":{}}}}})
    assert m.extended_contract_report(a,b)["removed_response_media"]=={("/x","post","200"):("text/plain",)}

def test_references_and_inventory_rejected():
    with pytest.raises(ValueError):m.extended_contract_report(schema({"parameters":[{"$ref":"#/p"}]}),schema({}))
    with pytest.raises(ValueError):m.extended_contract_report(schema({}),schema({}),maximum=0)

def test_optional_addition_compatible():
    assert m.require_extended_compatibility(schema({}),schema({"parameters":[parameter()]}))["removed_parameters"]=={}
