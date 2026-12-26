from pyweb.collection_bounded_cartesian import CartesianIndex
c=CartesianIndex([[1,2],['a','b']])

def test_case_1():
    assert c.shape()==(2,2)

def test_case_2():
    assert c.count()==4

def test_case_3():
    assert c.dimensions()==2

def test_case_4():
    assert c.coordinates(2)==(1,0)

def test_case_5():
    assert c.index([1,0])==2

def test_case_6():
    assert c.row(2)==(2,'a')

def test_case_7():
    assert c.rows()==((1,'a'),(1,'b'),(2,'a'),(2,'b'))

def test_case_8():
    assert c.first()==(1,'a')

def test_case_9():
    assert c.last()==(2,'b')

def test_case_10():
    assert c.page(1,2)==((1,'b'),(2,'a'))
