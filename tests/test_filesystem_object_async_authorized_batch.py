import asyncio
import pytest
from pyweb.filesystem_object_key_policy import async_object_batch_execute

def test_authorize_all_before_operation():
    calls=[]
    async def authorize(actor,action,key):return key.endswith("/a")
    with pytest.raises(PermissionError):
        asyncio.run(async_object_batch_execute("tenant",["a","b"],calls.append,actor="owner",authorize=authorize,action="read"))
    assert calls==[]

def test_async_operation():
    async def operation(key):return key.upper()
    result=asyncio.run(async_object_batch_execute("tenant",["a","b"],operation,actor="owner",authorize=lambda *args:True,action="read"))
    assert result=={"tenant/a":"TENANT/A","tenant/b":"TENANT/B"}

def test_reject_path_traversal():
    with pytest.raises(ValueError):
        asyncio.run(async_object_batch_execute("tenant",["../a"],str,actor="owner",authorize=lambda *args:True,action="read"))
