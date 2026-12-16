from pyweb.collections import LazyCollection

def test_minimum():
    assert LazyCollection([3,1,2]).min()==1
    assert LazyCollection([]).min(default=9)==9

def test_maximum():
    assert LazyCollection([{"n":2},{"n":7}]).max("n")==7

def test_last():
    assert LazyCollection([1,2,3]).last(lambda x:x%2==0)==2
    assert LazyCollection([]).last(default=5)==5

def test_map_spread():
    assert LazyCollection([(1,2),(3,4)]).map_spread(lambda a,b:a+b).all()==[3,7]

def test_intersperse():
    assert LazyCollection([1,2,3]).intersperse(0).all()==[1,0,2,0,3]
    assert LazyCollection([]).intersperse(0).all()==[]
