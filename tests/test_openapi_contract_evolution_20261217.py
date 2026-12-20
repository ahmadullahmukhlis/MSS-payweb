import pytest
from pyweb import frontend_api_contract_breaking_diff as m
def schema(op):return {"paths":{"/a":{"get":op}}}
def op(**kwargs):return {"operationId":"read",**kwargs}

def test_operation_map():
    assert list(m.operation_map(schema(op())))==[("/a","get")]

def test_added_operations():
    assert m.added_operations({"paths":{}},schema(op()))==(("/a","get"),)

def test_response_codes():
    assert m.response_codes(op(responses={"200":{}}))=={"200"}

def test_removed_responses():
    assert m.removed_responses(schema(op(responses={"200":{}})),schema(op()))=={("/a","get"):("200",)}

def test_required_parameters():
    assert m.required_parameters(op(parameters=[{"in":"query","name":"q","required":True}]))=={("query","q")}

def test_new_required_parameters():
    assert m.new_required_parameters(schema(op()),schema(op(parameters=[{"in":"query","name":"q","required":True}])))=={("/a","get"):(("query","q"),)}

def test_required_body_changes():
    assert m.required_body_changes(schema(op()),schema(op(requestBody={"required":True})))==(("/a","get"),)

def test_contract_report():
    assert m.contract_report(schema(op()),schema(op()))["removed"]==[]

def test_breaking_candidates():
    assert m.breaking_candidates(m.contract_report(schema(op()),{"paths":{}}))==("removed",)

def test_require_no_detected_breaks():
    with pytest.raises(ValueError):m.require_no_detected_breaks(schema(op()),{"paths":{}})
