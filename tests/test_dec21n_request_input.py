import pytest
from pyweb.request_input import RequestInput as R

def test_strict_string():
    assert R({'a':'x'}).strict_string('a') == 'x'
    with pytest.raises(ValueError):
        R({'a':1}).strict_string('a')


def test_strict_float():
    assert R({'a':1.0}).strict_float('a') == 1.0
    with pytest.raises(ValueError):
        R({'a':1}).strict_float('a')


def test_is_null():
    assert R({'a':None}).is_null('a') and not R({}).is_null('a')


def test_non_null():
    assert R({'a':False}).non_null('a') is False
    with pytest.raises(ValueError):
        R({'a':None}).non_null('a')


def test_reject_unknown():
    assert R({'a':1}).reject_unknown('a').count() == 1
    with pytest.raises(ValueError):
        R({'a':1}).reject_unknown('b')


def test_exactly_one_of():
    assert R({'a':None}).exactly_one_of('a','b') == ('a',None)
    with pytest.raises(ValueError):
        R({'a':1,'b':2}).exactly_one_of('a','b')


def test_distinct_string_array():
    assert R({'a':['x','y']}).distinct_string_array('a') == ['x','y']
    with pytest.raises(ValueError):
        R({'a':['x','x']}).distinct_string_array('a')


def test_positive_integer():
    assert R({'a':2}).positive_integer('a') == 2
    with pytest.raises(ValueError):
        R({'a':True}).positive_integer('a')


def test_string_bytes():
    assert R({'a':'é'}).string_bytes('a',maximum=2) == 'é'
    with pytest.raises(ValueError):
        R({'a':'é'}).string_bytes('a',maximum=1)


def test_validated():
    assert R({'a':2}).validated({'a':'required|integer'}).all() == {'a':2}
    with pytest.raises(ValueError):
        R({'a':'2'}).validated({'a':'required|integer'})
