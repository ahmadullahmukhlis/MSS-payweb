from pyweb.config_weighted_choice import WeightedChoice
from fractions import Fraction
from random import Random
w=WeightedChoice([('a',1),('b',3)])

def test_case_1():
    assert w.total()==4

def test_case_2():
    assert w.keys()==('a','b')

def test_case_3():
    assert w.weight('b')==3

def test_case_4():
    assert w.probability('b')==Fraction(3,4)

def test_case_5():
    assert w.select(1)=='b'

def test_case_6():
    assert w.sample(Random(0))=='b'

def test_case_7():
    assert w.intervals()==(('a',0,1),('b',1,4))

def test_case_8():
    assert w.most_weighted()=='b'

def test_case_9():
    assert w.least_weighted()=='a'

def test_case_10():
    assert sum(w.probabilities().values())==1
