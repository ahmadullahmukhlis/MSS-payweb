import asyncio
from decimal import Decimal

import pytest

from pyweb.collection_async import collect_async


def run(coro):
    return asyncio.run(coro)


async def source():
    for item in [1, 2, 1]:
        yield item


def test_count():
    assert run(collect_async(source()).count()) == 3


def test_pluck():
    assert run(collect_async([{"a": {"b": 3}}]).pluck("a.b").collect()).all() == [3]


def test_count_by():
    async def key(value):
        return value % 2
    assert run(collect_async(source()).count_by(key)) == {1: 2, 0: 1}


def test_group_by():
    result = run(collect_async(source()).group_by(lambda n: n % 2))
    assert result[1].all() == [1, 1]
    assert result[0].all() == [2]


def test_key_by():
    rows = [{"id": 1, "v": "a"}, {"id": 1, "v": "b"}]
    assert run(collect_async(rows).key_by("id")) == {1: rows[1]}


def test_partition():
    yes, no = run(collect_async(source()).partition(lambda n: n == 1))
    assert yes.all() == [1, 1]
    assert no.all() == [2]


def test_last():
    assert run(collect_async(source()).last(lambda n: n == 2)) == 2
    assert run(collect_async([]).last(default=42)) == 42


def test_sole():
    assert run(collect_async(source()).sole(lambda n: n == 2)) == 2
    with pytest.raises(ValueError):
        run(collect_async(source()).sole())
    with pytest.raises(LookupError):
        run(collect_async([]).sole())


def test_sum():
    assert run(collect_async(source()).sum()) == 4
    assert run(collect_async([]).sum()) == 0


def test_average():
    assert run(collect_async([Decimal("1.1"), Decimal("2.1")]).average()) == Decimal("1.6")
    assert run(collect_async([]).average()) is None


@pytest.mark.parametrize("name,args", [
    ("count", ()), ("count_by", ()), ("group_by", (lambda x: x,)),
    ("key_by", (lambda x: x,)), ("partition", (lambda x: True,)),
    ("last", ()), ("sole", (lambda x: False,)), ("sum", ()), ("average", ()),
])
def test_budget(name, args):
    with pytest.raises(ValueError):
        run(getattr(collect_async([1, 2]), name)(*args, maximum=1))


def test_source_closes_on_failure():
    closed = []
    async def rows():
        try:
            yield 1
            yield 2
        finally:
            closed.append(True)
    with pytest.raises(ValueError):
        run(collect_async(rows()).count(maximum=1))
    assert closed == [True]
