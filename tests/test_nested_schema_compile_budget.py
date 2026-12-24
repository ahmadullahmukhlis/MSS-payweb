from itertools import repeat
import pytest
from pyweb.nested_validation import Field,Object,Each,NestedValidator

def test_rule_inventory_bounded():
    with pytest.raises(ValueError,match="rule budget"):
        NestedValidator(Object({"name":Field(repeat("string"))}))
    with pytest.raises(ValueError,match="rule budget"):
        NestedValidator(Object({"name":Field("|".join(["string"]*101))}))

def test_schema_budget_counts_shared_subtrees():
    leaf=Object({"name":Field("string")})
    schema=Object({"a":leaf,"b":leaf})
    with pytest.raises(ValueError,match="node budget"):NestedValidator(schema,max_schema_nodes=4)
    assert NestedValidator(schema,max_schema_nodes=5).validate({"a":{"name":"x"},"b":{"name":"y"}})=={"a":{"name":"x"},"b":{"name":"y"}}

def test_array_item_is_counted():
    schema=Object({"items":Each(Field("integer"))})
    with pytest.raises(ValueError):NestedValidator(schema,max_schema_nodes=2)
    assert NestedValidator(schema,max_schema_nodes=3).validate({"items":[1,2]})=={"items":[1,2]}

def test_invalid_limits_and_messages():
    for value in (True,0,100001):
        with pytest.raises(ValueError):NestedValidator(Object({}),max_schema_nodes=value)
    with pytest.raises(ValueError):NestedValidator(Object({}),messages={str(i):"x" for i in range(1001)})
