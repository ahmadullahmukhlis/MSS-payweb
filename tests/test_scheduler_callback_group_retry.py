import asyncio
import pytest
from pyweb.scheduler_callback_isolation import run_callbacks,callback_retry_async_authorized,failed_names

def test_authorized_retry():
    def fail():raise RuntimeError("failure")
    original=run_callbacks({"a":fail,"b":lambda:None})
    calls=[]
    async def retry():calls.append("a")
    async def allow(actor,name):return actor=="owner"
    with pytest.raises(PermissionError):
        asyncio.run(callback_retry_async_authorized({"a":retry,"b":lambda:None},original,actor="guest",authorize=allow))
    assert calls==[]
    result=asyncio.run(callback_retry_async_authorized({"a":retry,"b":lambda:None},original,actor="owner",authorize=allow))
    assert not failed_names(result)
    assert calls==["a"]
