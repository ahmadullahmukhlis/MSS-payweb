import pytest
from pyweb.collections import Collection, LazyCollection

def test_take_until():
    assert Collection([1,2,3]).take_until(lambda x: x == 2).all() == [1]
    assert Collection([1]).take_until(lambda x: False).all() == [1]

def test_skip_until():
    assert Collection([1,2,3]).skip_until(lambda x: x == 2).all() == [2,3]
    assert Collection([1]).skip_until(lambda x: False).all() == []

def test_when():
    source = Collection([1,2])
    assert source.when(True, lambda c: c.take(1)).all() == [1]
    assert source.when(False, lambda c: c.take(1)) is source
    assert source.when(False, lambda c: c.take(1), lambda c: c.skip(1)).all() == [2]
    with pytest.raises(TypeError):
        source.when(True, lambda c: 1)

def test_unless():
    assert Collection([1,2]).unless(False, lambda c: c.skip(1)).all() == [2]
    with pytest.raises(TypeError):
        Collection().unless(1, lambda c: c)

def test_search():
    assert Collection([1,2]).search(lambda x: x == 1) == 0
    assert Collection().search(bool, -1) == -1

def test_where_strict():
    assert Collection([{'n': True}, {'n': 1}, {}]).where_strict('n', 1).all() == [{'n': 1}]

def test_where_missing():
    assert Collection([{'n': None}, {}]).where_missing('n').all() == [{}]

def test_where_present():
    assert Collection([{'n': None}, {}]).where_present('n').all() == [{'n': None}]

def test_lazy():
    c = Collection([1,2])
    assert isinstance(c.lazy(), LazyCollection)
    assert c.lazy().take(1).all() == [1]
    assert c.lazy().all() == [1,2]

def test_zip_longest():
    assert Collection([1,2]).zip_longest(['a'], fillvalue='?').all() == [(1,'a'),(2,'?')]
