from pyweb.config_integer_sequence import IntegerSequence
s=IntegerSequence(2,10,3)

def test_case_1():
    assert s.count()==3

def test_case_2():
    assert s.values()==(2,5,8)

def test_case_3():
    assert s.contains(5) and not s.contains(5.0)

def test_case_4():
    assert s.index(8)==2

def test_case_5():
    assert s.value(1)==5

def test_case_6():
    assert s.first()==2

def test_case_7():
    assert s.last()==8

def test_case_8():
    assert s.total()==15

def test_case_9():
    assert s.page(1,1)==(5,)

def test_case_10():
    assert s.reverse()==(8,5,2)
