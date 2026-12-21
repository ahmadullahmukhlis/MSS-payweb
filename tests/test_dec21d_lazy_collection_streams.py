from pyweb.collections import LazyCollection

def test_map_indexed():
    c=LazyCollection([1,2,3,4])
    assert c.map_indexed(lambda i,v:i+v).all()==[1,3,5,7]

def test_filter_indexed():
    c=LazyCollection([1,2,3,4])
    assert c.filter_indexed(lambda i,v:i%2==0).all()==[1,3]

def test_nth():
    c=LazyCollection([1,2,3,4])
    assert c.nth(2,1).all()==[2,4]

def test_pairwise():
    c=LazyCollection([1,2,3,4])
    assert c.pairwise().all()==[(1,2),(2,3),(3,4)]

def test_take_until():
    c=LazyCollection([1,2,3,4])
    assert c.take_until(lambda v:v==3).all()==[1,2]

def test_skip_until():
    c=LazyCollection([1,2,3,4])
    assert c.skip_until(lambda v:v==3).all()==[3,4]

def test_window_sums():
    c=LazyCollection([1,2,3,4])
    assert c.window_sums(2).all()==[3,5,7]

def test_where_null():
    c=LazyCollection([1,2,3,4])
    assert LazyCollection([{'a':None},{'a':1}]).where_null('a').all()==[{'a':None}]

def test_where_not_null():
    c=LazyCollection([1,2,3,4])
    assert LazyCollection([{'a':None},{'a':1}]).where_not_null('a').all()==[{'a':1}]

def test_bounded():
    c=LazyCollection([1,2,3,4])
    assert c.bounded(4).all()==[1,2,3,4]
