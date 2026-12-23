import pytest
from pyweb.rule_builder import Rules

def test_declarative_rules():
    integer = Rules.predicate(lambda v,d: type(v) is int)
    text = Rules.predicate(lambda v,d: isinstance(v,str))
    assert Rules.negate(integer).check("x",{})
    assert Rules.exactly_one(integer,text).check(1,{})
    assert not Rules.exactly_one(integer,integer).check(1,{})
    assert Rules.nullable(integer).check(None,{})
    assert Rules.same_as("a").check(1,{"a":1})
    assert not Rules.same_as("a").check(True,{"a":1})
    assert Rules.different_from("a").check(True,{"a":1})
    assert not Rules.different_from("a").check(1,{})
    assert Rules.text_length(1,2).check("اب",{})
    assert Rules.array_length(1,2).check([1],{})
    shape = Rules.object_shape({"a":integer})
    assert shape.check({"a":1},{})
    assert not shape.check({"a":1,"b":2},{})
    assert Rules.object_shape({"a":integer},allow_extra=True).check({"a":1,"b":2},{})
    assert Rules.finite_between(0,2).check(1.5,{})
    assert not Rules.finite_between(0,2).check(float("nan"),{})
    assert Rules.each_key(text).check({"a":1},{})
    assert not Rules.each_key(text).check({1:"a"},{})
    with pytest.raises(ValueError):
        Rules.array_length(2,1)
