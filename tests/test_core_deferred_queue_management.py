import asyncio
import pytest
from pyweb.http_deferred_callbacks import DeferredQueue


async def noop():
    pass


def test_contains():
    q = DeferredQueue()
    q.add("a", noop)
    assert q.contains("a")
    assert not q.contains("b")


def test_capacity():
    q = DeferredQueue(maximum=2)
    q.add("a", noop)
    assert q.remaining_capacity() == 1
    q.discard()
    assert q.remaining_capacity() == 0


def test_replace():
    seen = []
    async def replacement():
        seen.append("new")
    q = DeferredQueue()
    q.add("a", noop)
    q.replace("a", replacement)
    assert asyncio.run(q.run())[0].status == "completed"
    assert seen == ["new"]
    with pytest.raises(RuntimeError):
        q.replace("a", noop)


def test_cancel_many():
    q = DeferredQueue()
    q.add("a", noop)
    q.add("b", noop)
    assert q.cancel_many(["a", "missing", "a"]) == ("a",)
    assert q.pending() == ("b",)


def test_move_to_end():
    q = DeferredQueue()
    q.add("a", noop)
    q.add("b", noop)
    q.move_to_end("a")
    assert tuple(row.name for row in asyncio.run(q.run())) == ("b", "a")
