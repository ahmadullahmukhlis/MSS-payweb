import asyncio
import json
import pytest
from pyweb.http_prefer_return import async_preference_callback,async_preference_create

def test_async_renderer():
    calls=[]
    async def render():
        calls.append(True)
        return {"id":1}
    async def run():
        minimal=await async_preference_callback("return=minimal",render)
        assert minimal.status_code==204 and not calls
        result=await async_preference_create("return=representation",render,location="/items/1")
        assert result.status_code==201 and result.headers["location"]=="/items/1"
        assert json.loads(result.body)=={"id":1}
        assert len(calls)==1
        default=await async_preference_callback("",lambda:{"ok":True})
        assert "preference-applied" not in default.headers
    asyncio.run(run())

def test_invalid_location_before_render():
    def render():raise AssertionError("Must not render")
    with pytest.raises(ValueError):
        asyncio.run(async_preference_create("",render,location="//external"))
