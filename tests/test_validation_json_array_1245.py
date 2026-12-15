from pyweb.validation import Validator

def test_json_array_requires_array_and_strict_nested_values():
    validator=Validator({"data":"required|json_array"})
    assert validator.passes({"data":"[]"})
    assert validator.passes({"data":'[{"a":1},null]'})
    for value in ('{"a":1}','null','[NaN]','[1e999]','[{"a":1,"a":2}]'):
        assert validator.fails({"data":value})
