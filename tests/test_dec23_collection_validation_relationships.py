import pytest
from pyweb import validation_collections as v


def test_order_and_relationship_rules():
    assert v.strict_unique_items([True, 1])
    assert not v.strict_unique_items([{"x":1},{"x":1}])
    assert v.strictly_sorted_items([1,2,3])
    assert v.strictly_sorted_items([3,2,1],descending=True)
    assert not v.strictly_sorted_items([1,1])
    assert v.nondecreasing_items([1,1,2])
    assert not v.nondecreasing_items([2,1])
    assert v.allowed_item_types([1,"x"],[int,str])
    assert not v.allowed_item_types([True],[int])
    assert v.required_item_values([1,2],[2])
    assert not v.required_item_values([1],[True])
    assert v.forbidden_item_values([1],[True])
    assert not v.forbidden_item_values([1],[1])
    assert v.item_match_range([1,2,3],lambda x:x>1,2,2)
    assert not v.item_match_range([1,2,3],lambda x:x>1,3,3)
    assert v.mapping_value_rule({"a":1},lambda x:type(x) is int)
    assert not v.mapping_value_rule({"a":True},lambda x:type(x) is int)
    assert v.mapping_key_rule({"a":1},lambda k:k.isalpha())
    assert not v.mapping_key_rule({"1":1},lambda k:k.isalpha())
    assert v.related_items([1,3,5],lambda a,b:b-a==2)
    assert not v.related_items([1,4,5],lambda a,b:b-a==2)
    with pytest.raises(ValueError):
        v.strict_unique_items([1,2],maximum=1)
    with pytest.raises(TypeError):
        v.item_match_range([1],lambda x:1,0,1)
