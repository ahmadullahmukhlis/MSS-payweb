import pytest
from pyweb import validation_collections as m

def test_validate_count():
    assert m.validate_count([1,2],1,2)

def test_duplicate_indices():
    assert m.bounded_duplicate_indices([[1],[2],[1]])==(2,)

def test_missing_keys():
    assert m.missing_keys({"a":1},["a","b"])==("b",)

def test_unexpected_keys():
    assert m.unexpected_keys({"a":1,"b":2},["a"])==("b",)

def test_key_report():
    assert not m.key_report({"x":1},required=["a"],allowed=["a"])["valid"]

def test_matching_indices():
    assert m.matching_indices([1,2,3],lambda x:x>1)==(1,2)

def test_exact_match_count():
    assert m.exact_match_count([1,2],lambda x:x==2,1)

def test_partition_items():
    assert m.partition_items([0,1],lambda x:x==1)=={"accepted":(1,),"rejected":(0,)}

def test_require_unique_by():
    with pytest.raises(ValueError):
        m.require_unique_by([{"id":1},{"id":1}],lambda x:x["id"])

def test_validate_records():
    assert m.validate_records([{"a":1},{}],required=["a"],allowed=["a"])[1]["missing"]==("a",)
