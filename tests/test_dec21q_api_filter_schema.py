import pytest
from pyweb import api_filter_schema as f
S={"age":int,"name":str}
def test_keys(): assert f.filter_keys(S)==("age","name")
def test_unknown(): assert f.unknown_filters({"x":"1"},S)==("x",)
def test_missing(): assert f.missing_filters({"a":None},["a","b","b"])==("b",)
def test_select(): assert f.select_filter_schema(S,["name"])=={"name":str}
def test_merge():
    assert f.merge_filter_schema({"age":int},{"name":str})==S
    with pytest.raises(ValueError): f.merge_filter_schema(S,S)
def test_defaults(): assert f.filter_defaults({"age":"2"},S,{"age":"1"})=={"age":2}
def test_pairs():
    assert f.filter_pairs([("age","2")],S)=={"age":2}
    with pytest.raises(ValueError): f.filter_pairs([("age","1"),("age","2")],S)
def test_diff(): assert f.filter_schema_diff(S,{"age":str,"x":int})=={"added":("x",),"removed":("name",),"changed":("age",)}
def test_subset(): assert f.filter_subset({"age":"1","name":"a"},S,["age"])=={"age":1}
def test_apply():
    assert f.apply_filter_predicates([1,2,3],{"age":2},{"age":lambda row,value:row>=value})==[2,3]
    with pytest.raises(TypeError): f.apply_filter_predicates([1],{"age":2},{"age":lambda row,value:1})
