from pyweb.collection_permutation_index import Permutation
p=Permutation([2,0,1])

def test_case_1():
    assert p.indices()==(2,0,1)

def test_case_2():
    assert p.size()==3

def test_case_3():
    assert p.apply('abc')==('c','a','b')

def test_case_4():
    assert p.inverse().indices()==(1,2,0)

def test_case_5():
    assert p.compose(p.inverse()).is_identity()

def test_case_6():
    assert Permutation([0,2,1]).fixed_points()==(0,)

def test_case_7():
    assert Permutation([]).is_identity()

def test_case_8():
    assert p.cycles()==((0,2,1),)

def test_case_9():
    assert p.parity()==0 and Permutation([1,0]).parity()==1

def test_case_10():
    assert p.moved_count()==3
