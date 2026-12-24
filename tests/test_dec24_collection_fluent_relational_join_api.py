import pytest
from itertools import repeat
from pyweb.collections import collect

def test_six_join_modes_and_composite_keys():
    a={"tenant":"x","id":1}
    b={"tenant":"x","id":2}
    c={"tenant":"y","id":1}
    d={"org":"x","owner":1}
    e={"org":"x","owner":3}
    rows=collect([a,b,c])
    options=dict(left_keys=["tenant","id"],right_keys=["org","owner"])
    assert rows.inner_join([d,e],**options).all()==[(a,d)]
    assert rows.left_join([d,e],**options).all()==[(a,d),(b,None),(c,None)]
    assert rows.right_join([d,e],**options).all()==[(a,d),(None,e)]
    assert rows.full_join([d,e],**options).all()==[(a,d),(b,None),(c,None),(None,e)]
    assert rows.semi_join([d,e],**options).all()==[a]
    assert rows.anti_join([d,e],**options).all()==[b,c]
    assert rows.inner_join([d],**options)[0][0] is a

def test_null_and_cardinality_policies():
    rows=collect([{"id":None}])
    assert rows.inner_join([{"id":None}],left_keys=["id"]).is_empty()
    assert rows.inner_join([{"id":None}],left_keys=["id"],nulls_match=True).count()==1
    with pytest.raises(ValueError):
        collect([{"id":1}]).inner_join([{"id":1},{"id":1}],left_keys=["id"],cardinality="many_to_one")

def test_bounded_input_and_output():
    rows=collect([{"id":1}])
    with pytest.raises(ValueError):rows.inner_join(repeat({"id":1}),left_keys=["id"],max_inputs=3)
    with pytest.raises(ValueError):rows.inner_join([{"id":1},{"id":1}],left_keys=["id"],max_output=1)

def test_required_match_and_projection():
    rows=collect([{"id":1},{"id":2}])
    right=[{"owner":1,"name":"A"}]
    options=dict(left_keys=["id"],right_keys=["owner"])
    with pytest.raises(ValueError):rows.require_join_match(right,**options)
    assert rows.left_join(right,**options).project_join(["id"],["name"]).all()==[
        {"id":1,"name":"A"},{"id":2,"name":None}]
    with pytest.raises(ValueError):rows.left_join(right,**options).project_join(["id"],["id"])
