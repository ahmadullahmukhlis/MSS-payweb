import asyncio
from unittest.mock import Mock
import pytest
from pyweb import queue_async_handler_bridge as m
def test_handler():
    async def handler(value):return value+1
    assert m.async_handler(handler)(2)==3
    queue=Mock()
    m.register_async_handler(queue,"test",handler)
    assert queue.register.call_args.args[1](4)==5
def test_leased():
    context=Mock();context.heartbeat.return_value=True
    async def handler(value,context):return value
    assert m.leased_async_handler(handler,timeout=2,interval=.1,lease_seconds=10)("a",context)=="a"
def test_timeout():
    async def handler(value):await asyncio.sleep(1)
    with pytest.raises(TimeoutError):m.async_handler(handler,timeout=.001)(None)
