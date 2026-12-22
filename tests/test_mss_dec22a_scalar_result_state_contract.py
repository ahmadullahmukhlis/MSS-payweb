import pytest
from pyweb import database_query_scalar_null_contract as m
@pytest.fixture
def query(monkeypatch):
    monkeypatch.setattr(m,"scalar_or_missing",lambda q,c:q[c])
    return {"a":{"found":True,"value":4},"b":{"found":True,"value":None},"c":{"found":False,"value":None}}

def test_validate_scalar_result(query):
    assert m.validate_scalar_result(query["c"])==query["c"]

def test_scalar_matches_strict(query):
    assert not m.scalar_matches_strict(query,"a",4.0)

def test_scalar_require_type(query):
    assert m.scalar_require_type(query,"a",int)==4

def test_scalar_require_predicate(query):
    assert m.scalar_require_predicate(query,"a",lambda v:v==4)

def test_scalar_result_map(query):
    assert m.scalar_result_map(query["a"],lambda v:v+1)["value"]==5

def test_scalar_result_coalesce(query):
    assert m.scalar_result_coalesce([query["b"],query["a"]])==4

def test_scalar_state_counts(query):
    assert m.scalar_state_counts(query.values())=={"missing":1,"null":1,"value":1}

def test_scalar_result_changed(query):
    assert m.scalar_result_changed(query["b"],query["c"])

def test_scalar_result_require_state(query):
    assert m.scalar_result_require_state(query["b"],"null")==query["b"]

def test_scalar_result_partition(query):
    assert m.scalar_result_partition(query.values())["value"]==(0,)

def test_invalid_result():
    with pytest.raises(ValueError): m.validate_scalar_result({"found":False,"value":1})
