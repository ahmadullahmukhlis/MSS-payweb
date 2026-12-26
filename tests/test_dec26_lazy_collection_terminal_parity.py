import pytest

from pyweb.collections import LazyCollection


def test_count_by():
    assert LazyCollection([1, 2, 1]).count_by() == {1: 2, 2: 1}


def test_group_by():
    rows = [{"id": 1, "kind": "x"}, {"id": 2, "kind": "x"}]
    assert LazyCollection(rows).group_by("kind")["x"].all() == rows


def test_key_by():
    rows = [{"id": 1, "v": "old"}, {"id": 1, "v": "new"}]
    assert LazyCollection(rows).key_by("id") == {1: rows[-1]}


def test_map_to_groups():
    assert LazyCollection([1, 2]).map_to_groups(lambda n: {"x": n})["x"].all() == [1, 2]
    with pytest.raises(ValueError):
        LazyCollection([1]).map_to_groups(lambda n: {"x": n, "y": n}, max_pairs=1)


def test_partition():
    yes, no = LazyCollection([1, 2, 3]).partition(lambda n: n % 2)
    assert yes.all() == [1, 3]
    assert no.all() == [2]


def test_duplicates_lazy():
    seen = []
    def source():
        for value in [1, 1, 2, 1]:
            seen.append(value)
            yield value
    result = LazyCollection(source()).duplicates()
    assert not seen
    assert result.all() == [1, 1]


def test_median():
    assert LazyCollection([4, 1, 2, 3]).median() == 2.5
    assert LazyCollection([]).median() is None


def test_mode():
    assert LazyCollection([2, 1, 2, 1, 3]).mode().all() == [2, 1]
    assert LazyCollection([]).mode().all() == []


def test_sort_by_deferred_and_stable():
    seen = []
    def source():
        for row in [(2, "a"), (1, "b"), (2, "c")]:
            seen.append(row)
            yield row
    result = LazyCollection(source()).sort_by(lambda row: row[0], descending=True)
    assert not seen
    assert result.all() == [(2, "a"), (2, "c"), (1, "b")]


def test_reverse_deferred():
    result = LazyCollection(iter([1, 2, 3])).reverse()
    assert result.all() == [3, 2, 1]


@pytest.mark.parametrize("method,args", [
    ("count_by", ()), ("group_by", (lambda x: x,)),
    ("key_by", (lambda x: x,)), ("map_to_groups", (lambda x: {"x": x},)),
    ("partition", (bool,)), ("duplicates", ()), ("median", ()),
    ("mode", ()), ("sort_by", ()), ("reverse", ()),
])
def test_budget(method, args):
    with pytest.raises(ValueError):
        result = getattr(LazyCollection([1, 2]), method)(*args, max_items=1)
        if isinstance(result, LazyCollection):
            result.all()


def test_async_callback_is_rejected():
    async def key(value):
        return value
    with pytest.raises(TypeError):
        LazyCollection([1]).count_by(key)
