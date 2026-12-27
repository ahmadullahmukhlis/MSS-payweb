import asyncio
from unittest.mock import AsyncMock
import pytest
from pyweb.advanced import Factory

def test_async_factory_operations():
    async def run():
        f=Factory(dict,lambda:{"x":1})
        f._persist_async=AsyncMock(side_effect=lambda session,objects:objects)
        assert await f.create_async(None,x=2)=={"x":2}
        assert await f.create_many_async(None,2)==[{"x":1}]*2
        assert await f.create_sequence_async(None,[{"x":3}])==[{"x":3}]
        assert await f.create_repeating_async(None,2,[{"x":4}])==[{"x":4}]*2
        assert await f.create_indexed_async(None,2,lambda i:{"x":i})==[{"x":0},{"x":1}]
        assert await f.create_for_each_async(None,[5],lambda v:{"x":v})==[{"x":5}]
        with pytest.raises(RuntimeError):
            await Factory(dict,lambda:{}).create_async(None)
    asyncio.run(run())

def test_factory_state_operations():
    f=Factory(dict,lambda:{"x":1})
    assert f.raw_for_each([2],lambda v:{"x":v})==[{"x":2}]
    assert f.with_defaults(x=2,y=3).raw()=={"x":1,"y":3}
    assert f.require_non_null("x").raw()=={"x":1}
    with pytest.raises(ValueError):f.require_non_null("y").raw()
    assert f.copy_field("x","y").raw()=={"x":1,"y":1}
