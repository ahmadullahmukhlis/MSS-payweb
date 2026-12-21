import pytest

from pyweb.collections import collect


def test_is_not_empty():
    assert collect([0]).is_not_empty()
    assert not collect().is_not_empty()


def test_contains_strict():
    assert not collect([1]).contains_strict(True)
    assert collect([True]).contains_strict(True)


def test_doesnt_contain():
    assert collect([1]).doesnt_contain(2)
    assert not collect([1]).doesnt_contain(1)


def test_where_null():
    assert collect([{}, {"a": None}, {"a": 0}]).where_null("a").all() == [{"a": None}]


def test_where_not_null():
    assert collect([{}, {"a": None}, {"a": 0}]).where_not_null("a").all() == [{"a": 0}]


def test_where_between():
    rows = collect([{}, {"a": None}, {"a": 1}, {"a": 2}, {"a": 3}])
    assert rows.where_between("a", 1, 2).all() == [{"a": 1}, {"a": 2}]
    with pytest.raises(ValueError):
        rows.where_between("a", 2, 1)


def test_where_not_between():
    rows = collect([{}, {"a": None}, {"a": 0}, {"a": 1}, {"a": 2}, {"a": 3}])
    assert rows.where_not_between("a", 1, 2).all() == [{"a": 0}, {"a": 3}]
    with pytest.raises(ValueError):
        rows.where_not_between("a", 2, 1)


def test_first_where():
    rows = collect([{}, {"a": None}, {"a": 1}, {"a": 1, "b": 2}])
    assert rows.first_where("a", None) == {"a": None}
    assert rows.first_where("a", 1) == {"a": 1}
    assert rows.first_where("a", 2, "missing") == "missing"


def test_nth():
    rows = collect(range(7))
    assert rows.nth(2, 1).all() == [1, 3, 5]
    assert rows.nth(2, 10).all() == []
    with pytest.raises(ValueError):
        rows.nth(0)
    with pytest.raises(ValueError):
        rows.nth(1, -1)


def test_combine():
    assert collect(["a", "b"]).combine(iter([1, 2])) == {"a": 1, "b": 2}
    for keys, values in [(["a"], []), (["a"], [1, 2]), (["a", "a"], [1, 2])]:
        with pytest.raises(ValueError):
            collect(keys).combine(values)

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
