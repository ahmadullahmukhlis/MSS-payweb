from pyweb.collection_circular_index import CircularIndex
c=CircularIndex('abc')

def test_case_1():
    assert c.size()==3

def test_case_2():
    assert c.normalize(-1)==2

def test_case_3():
    assert c.value(3)=='a'

def test_case_4():
    assert c.next(2)==0

def test_case_5():
    assert c.previous(0)==2

def test_case_6():
    assert c.distance(2,1)==2

def test_case_7():
    assert c.rotate(1)==('b','c','a')

def test_case_8():
    assert c.window(2,4)==('c','a','b','c')

def test_case_9():
    assert c.shortest_distance(2,1)==1

def test_case_10():
    assert c.pairs()==(('a','b'),('b','c'),('c','a'))
