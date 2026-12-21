from pyweb.collections import LazyCollection

def test_where_strict():
    assert LazyCollection([{'x':True},{'x':1},{}]).where_strict('x',1).all() == [{'x':1}]

def test_where_present():
    assert LazyCollection([{}, {'x':None}]).where_present('x').all() == [{'x':None}]

def test_where_missing():
    assert LazyCollection([{}, {'x':None}]).where_missing('x').all() == [{}]

def test_zip_longest():
    assert LazyCollection([1,2]).zip_longest([3]).all() == [(1,3),(2,None)]

def test_search():
    assert LazyCollection([3,5]).search(lambda x: x == 5) == 1

def test_first_where():
    assert LazyCollection([{}, {'x':None}]).first_where('x',None) == {'x':None}

def test_count_where():
    assert LazyCollection(range(5)).count_where(lambda x: x % 2 == 0) == 3

def test_contains_strict():
    assert LazyCollection([1]).contains_strict(True) is False

def test_chain_map():
    assert LazyCollection([1]).chain_map(lambda x:x+2,lambda x:x*2).all() == [6]

def test_reduce_while():
    assert LazyCollection([1,2,9]).reduce_while(lambda a,b:a+b,lambda a,b:b<9,0) == 3
