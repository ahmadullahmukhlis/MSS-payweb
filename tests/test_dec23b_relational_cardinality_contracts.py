from pyweb.collection_relational_join import *

def test_composite_index():
    assert composite_index([{"a":1,"b":2}],["a","b"])=={(1,2):[{"a":1,"b":2}]}

def test_composite_inner_join():
    assert len(composite_inner_join([{"a":1}],[{"a":1}],["a"]))==1

def test_one_to_one_join():
    assert one_to_one_join([{"id":1}],[{"id":1}],"id")==[({"id":1},{"id":1})]

def test_many_to_one_join():
    assert many_to_one_join([{"id":1}],[{"id":2}],"id")==[({"id":1},None)]

def test_one_to_many_join():
    assert one_to_many_join([{"id":1}],[{"id":2}],"id")==[({"id":1},())]

def test_join_key_report():
    assert join_key_report([{"id":1}],[{"id":2}],"id")["left_only"]==(1,)

def test_bounded_inner_join():
    assert len(bounded_inner_join([{"id":1}],[{"id":1}],"id",maximum=1))==1

def test_join_require_match():
    assert len(join_require_match([{"id":1}],[{"id":1}],"id"))==1

def test_join_project():
    assert join_project([({"a":1},{"b":2})],["a"],["b"])==[{"a":1,"b":2}]

def test_group_join_count():
    assert group_join_count([{"id":1}],[{"id":1},{"id":1}],"id")==[({"id":1},2)]
