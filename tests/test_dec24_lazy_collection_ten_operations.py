import pytest
from itertools import count
from pyweb.collections import LazyCollection,Collection

def test_range_filters():
    rows=[{"n":0},{"n":1},{"n":2},{"n":3},{"n":None},{}]
    assert LazyCollection(rows).where_between("n",1,2).all()==rows[1:3]
    assert LazyCollection(rows).where_not_between("n",1,2).all()==[rows[0],rows[3]]
    with pytest.raises(ValueError):LazyCollection(rows).where_between("n",2,1)

def test_constructor_is_lazy():
    seen=[]
    rows=LazyCollection(count()).map_into(lambda n:seen.append(n) or str(n))
    assert seen==[]
    assert rows.take(2).all()==["0","1"]
    assert seen==[0,1]

def test_collapse_and_type_validation():
    assert LazyCollection([[1,2],(3,),Collection([4]),"abc",None]).collapse().all()==[1,2,3,4,"abc",None]
    stream=iter(LazyCollection([1,"bad"]).ensure(int))
    assert next(stream)==1
    with pytest.raises(TypeError):next(stream)

def test_percentage_and_budget():
    assert LazyCollection([1,2,3,4]).percentage(lambda v:v%2==0)==50
    assert LazyCollection([]).percentage(bool) is None
    with pytest.raises(ValueError):LazyCollection(count()).percentage(bool,max_items=3)

def test_right_padding():
    assert LazyCollection([1]).pad(3,None).all()==[1,None,None]
    assert LazyCollection(count()).pad(3).take(5).all()==list(range(5))
    assert LazyCollection([1,2]).pad(1).all()==[1,2]

def test_sole_value():
    assert LazyCollection([{"id":1},{"id":2}]).sole_value("id",lambda v:v["id"]==2)==2
    with pytest.raises(ValueError):LazyCollection([{"id":1},{"id":2}]).sole_value("id")

def test_padded_batches():
    assert [list(b) for b in LazyCollection([1,2,3]).batch_padded(2,fill=0)]==[[1,2],[3,0]]
    assert LazyCollection([]).batch_padded(2).all()==[]

def test_join_with_conjunction_and_budgets():
    assert LazyCollection(["a","b","c"]).join(", "," and ")=="a, b and c"
    assert LazyCollection(["a"]).join(", "," and ")=="a"
    assert LazyCollection([]).join()==""
    assert LazyCollection([{"s":"a"},{"s":"b"}]).join("/",key="s")=="a/b"
    with pytest.raises(ValueError):LazyCollection(["abc","def"]).join(max_chars=5)
    with pytest.raises(ValueError):LazyCollection(count()).map(str).join(max_items=3)
