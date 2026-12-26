from pyweb.collection_bitmask_index import BitmaskIndex
a=BitmaskIndex(5,[1,3])
b=BitmaskIndex(5,[2,3])

def test_case_1():
    assert a.size()==5

def test_case_2():
    assert a.count()==2

def test_case_3():
    assert a.contains(3)

def test_case_4():
    assert a.positions()==(1,3)

def test_case_5():
    assert a.union(b).positions()==(1,2,3)

def test_case_6():
    assert a.intersection(b).positions()==(3,)

def test_case_7():
    assert a.difference(b).positions()==(1,)

def test_case_8():
    assert a.symmetric_difference(b).positions()==(1,2)

def test_case_9():
    assert a.complement().positions()==(0,2,4)

def test_case_10():
    assert a.is_subset(a.union(b))
