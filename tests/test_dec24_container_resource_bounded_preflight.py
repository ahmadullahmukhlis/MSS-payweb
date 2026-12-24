from contextlib import contextmanager,asynccontextmanager
from itertools import count
import asyncio
import pytest
from pyweb.container import Container
from pyweb.container_managed_resources import managed_scope,resource_aliases,resource_groups,async_resource_with_timeout

def test_unbound_preflight_has_no_factory_side_effects():
    c=Container()
    events=[]
    @contextmanager
    def factory():
        events.append("open")
        yield 1
    c.bind("a",lambda _:factory())
    with pytest.raises(LookupError):
        with managed_scope(c,["a","missing"]):pass
    assert events==[]

def test_infinite_inventory_and_invalid_keys_rejected():
    c=Container()
    with pytest.raises(ValueError):
        with managed_scope(c,count()):pass
    with pytest.raises(ValueError):
        with managed_scope(c,[[]]):pass

def test_alias_snapshot():
    c=Container()
    @contextmanager
    def factory(value):yield value
    c.bind("a",lambda _:factory(1))
    c.bind("b",lambda _:factory(2))
    aliases={"value":"a"}
    scope=resource_aliases(c,aliases)
    aliases["value"]="b"
    with scope as values:assert values=={"value":1}

def test_group_inventory_budget():
    with pytest.raises(ValueError):resource_groups(Container(),{str(i):[] for i in range(33)})

def test_suppressed_timeout_still_rejected_and_closed():
    async def run():
        c=Container()
        closed=[]
        @asynccontextmanager
        async def manager():
            try:yield 1
            finally:closed.append(True)
        c.bind("a",lambda _:manager())
        async def callback(values):
            try:await asyncio.sleep(10)
            except asyncio.CancelledError:return values["a"]
        with pytest.raises(TimeoutError):
            await async_resource_with_timeout(c,["a"],callback,seconds=.001)
        assert closed==[True]
    asyncio.run(run())
