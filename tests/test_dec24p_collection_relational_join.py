import pytest
from itertools import repeat
from pyweb.collection_relational_join import relational_join

def test_composite_asymmetric_keys_and_outer_order():
    a=[{"tenant":1,"id":2},{"tenant":2,"id":2}]
    b=[{"org":1,"fk":2,"value":"x"},{"org":1,"fk":2,"value":"y"},{"org":3,"fk":2}]
    assert relational_join(a,b,left_keys=["tenant","id"],right_keys=["org","fk"],how="full")==[
        (a[0],b[0]),(a[0],b[1]),(a[1],None),(None,b[2])]
    assert relational_join(a,b,left_keys=["tenant","id"],right_keys=["org","fk"],how="semi")==a[:1]
    assert relational_join(a,b,left_keys=["tenant","id"],right_keys=["org","fk"],how="anti")==a[1:]

def test_null_policy():
    a=[{"id":None}];b=[{"id":None}]
    assert relational_join(a,b,left_keys=["id"],how="full")==[(a[0],None),(None,b[0])]
    assert relational_join(a,b,left_keys=["id"],nulls_match=True)==[(a[0],b[0])]

def test_cardinality_and_budgets():
    a=[{"id":1}]*2;b=[{"id":1}]*3
    assert len(relational_join(a,b,left_keys=["id"],max_output=6))==6
    with pytest.raises(ValueError,match="output"):relational_join(a,b,left_keys=["id"],max_output=5)
    for policy in ("one_to_one","one_to_many","many_to_one"):
        with pytest.raises(ValueError,match="cardinality"):relational_join(a,b,left_keys=["id"],cardinality=policy)
    with pytest.raises(ValueError,match="input"):relational_join(a,repeat({"id":1}),left_keys=["id"],max_inputs=4)

def test_preflight_and_empty_inputs():
    with pytest.raises(ValueError):relational_join([{}],[],left_keys=["id"])
    with pytest.raises(ValueError):relational_join([{"id":[]}],[],left_keys=["id"])
    with pytest.raises(ValueError):relational_join([],[],left_keys=["id","id"])
    assert relational_join([],[],left_keys=["id"],max_inputs=0,max_output=0)==[]
