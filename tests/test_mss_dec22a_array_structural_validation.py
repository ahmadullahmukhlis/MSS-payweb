import pytest
from pyweb import validation_array_cardinality as m

def test_array_strict_types():
    assert not m.array_strict_types([True],(int,))

def test_array_checked_items():
    assert m.array_checked_items([2],lambda v:v>1)

def test_array_partition_indices():
    assert m.array_partition_indices([1,2],lambda v:v==2)["matched"]==(1,)

def test_array_validation_report():
    assert m.array_validation_report([1],lambda v:False)["valid"] is False

def test_array_matrix_shape():
    assert m.array_matrix_shape([[1,2],[3,4]])==(2,2)

def test_array_matrix_require():
    assert m.array_matrix_require([[1]],1,1)==((1,),)

def test_array_equal_strict():
    assert not m.array_equal_strict([1],[True])

def test_array_require_sequence():
    assert m.array_require_sequence([1],[1])==(1,)

def test_array_pairwise_rule():
    assert m.array_pairwise_rule([1],[2],lambda a,b:a<b)

def test_array_require_distinct():
    assert m.array_require_distinct([1,True])==(1,True)

def test_ragged_matrix():
    with pytest.raises(ValueError): m.array_matrix_shape([[1],[2,3]])
