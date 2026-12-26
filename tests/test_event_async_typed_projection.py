import asyncio
import json
import pytest
from pyweb.event_payload_projection import async_typed_projection_apply,async_typed_projection_encode

def test_async_projection():
    async def transform(value):return value.upper()
    contract={"schema":{"fields":["name"],"required":["name"]},"types":{"name":str},"transforms":{"name":transform}}
    result=asyncio.run(async_typed_projection_encode({"name":"MSS","private":1},contract,actor="owner",authorize=lambda *args:True))
    assert json.loads(result)=={"name":"MSS"}
    with pytest.raises(ValueError):
        asyncio.run(async_typed_projection_encode({"name":"MSS"},contract,actor="owner",authorize=lambda *args:True,maximum=1))

def test_authorization_before_transform():
    calls=[]
    contract={"schema":{"fields":["a","b"]},"types":{},"transforms":{"a":calls.append}}
    with pytest.raises(PermissionError):
        asyncio.run(async_typed_projection_apply({"a":1,"b":2},contract,actor="owner",authorize=lambda actor,key:key=="a"))
    assert not calls
