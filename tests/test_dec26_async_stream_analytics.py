import asyncio
import pytest
from pyweb.collection_async import collect_async


def run(coro):
    return asyncio.run(coro)


def result(stream):
    return run(stream.collect()).all()


def test_min_max():
    assert run(collect_async([3, 1, 2]).min()) == 1
    assert run(collect_async([3, 1, 2]).max()) == 3
    assert run(collect_async([]).min(default=5)) == 5


def test_median_mode():
    assert run(collect_async([3, 1, 2, 4]).median()) == 2.5
    assert run(collect_async([1, 2, 1, 2]).mode()).all() == [1, 2]


def test_duplicates():
    assert result(collect_async([1, 1, 2, 1]).duplicates()) == [1, 1]


def test_sort():
    async def key(row):
        return row[0]
    assert result(collect_async([(2, "a"), (1, "b"), (2, "c")]).sort_by(key)) == [(1, "b"), (2, "a"), (2, "c")]


def test_reverse():
    assert result(collect_async([1, 2, 3]).reverse()) == [3, 2, 1]


def test_pairwise():
    assert result(collect_async([1, 2, 3]).pairwise()) == [(1, 2), (2, 3)]


def test_sliding():
    assert result(collect_async(range(7)).sliding(2, 3)) == [(0, 1), (3, 4)]


def test_flat_map():
    async def expand(x):
        async def values():
            yield x
            yield -x
        return values()
    assert result(collect_async([1, 2]).flat_map(expand)) == [1, -1, 2, -2]


def test_budget():
    with pytest.raises(ValueError):
        run(collect_async([1, 2]).median(maximum=1))
    with pytest.raises(ValueError):
        result(collect_async([1]).flat_map(lambda x: [x, x], maximum_per_item=1))
