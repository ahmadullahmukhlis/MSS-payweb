from pyweb import testing_eventual_assertions as m
import pytest

def test_assert_eventually_false():
    assert m.assert_eventually_false(lambda:False,timeout=0) is False

def test_assert_eventually_missing():
    assert m.assert_eventually_missing(lambda:[1],2,timeout=0)==[1]

def test_assert_eventually_predicate():
    assert m.assert_eventually_predicate(lambda:2,lambda v:v==2,timeout=0)==2

def test_assert_eventually_less():
    assert m.assert_eventually_less(lambda:2,3,timeout=0)==2

def test_assert_eventually_between():
    assert m.assert_eventually_between(lambda:2,1,3,timeout=0)==2

def test_assert_eventually_not_equal():
    assert m.assert_eventually_not_equal(lambda:2,1,timeout=0)==2

def test_assert_eventually_nonempty():
    assert m.assert_eventually_nonempty(lambda:[1],timeout=0)==[1]

def test_assert_eventually_empty():
    assert m.assert_eventually_empty(lambda:[],timeout=0)==[]

def test_assert_eventually_type():
    assert m.assert_eventually_type(lambda:1,int,timeout=0)==1

def test_assert_eventually_keys():
    assert m.assert_eventually_keys(lambda:{'a':1},['a'],timeout=0)=={'a':1}

def test_invalid():
    with pytest.raises(AssertionError): m.assert_eventually_false(lambda:True,timeout=0)
    with pytest.raises(AssertionError): m.assert_eventually_type(lambda:True,int,timeout=0)
