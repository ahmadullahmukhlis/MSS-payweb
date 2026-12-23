from pyweb.record_projection import *

def test_record_type_report():
    assert record_type_report({"a":True},{"a":int,"b":str})=={"missing":("b",),"invalid":("a",)}

def test_record_require_types():
    assert record_require_types({"a":1,"b":2},{"a":int})=={"a":1}

def test_record_transform():
    assert record_transform({"a":1},{"a":lambda x:x+1})=={"a":2}

def test_record_authorized():
    assert record_authorized({"a":1},["a"],actor="u",authorize=lambda a,k:True)=={"a":1}

def test_record_partition_fields():
    assert record_partition_fields({"a":1,"b":2},["a"])=={"selected":{"a":1},"remaining":{"b":2}}

def test_record_merge_disjoint():
    assert record_merge_disjoint({"a":1},{"b":2})=={"a":1,"b":2}

def test_record_require_constant():
    assert record_require_constant({"a":1,"b":2},{"a":1})=={"a":1,"b":2}

def test_record_group_by():
    assert record_group_by([{"a":1},{"a":1}],"a")=={1:[{"a":1},{"a":1}]}

def test_record_unique_index():
    assert record_unique_index([{"a":1}],["a"])=={(1,):{"a":1}}

def test_record_validate_batch():
    assert record_validate_batch([{"a":1}],{"a":int})==({"a":1},)
