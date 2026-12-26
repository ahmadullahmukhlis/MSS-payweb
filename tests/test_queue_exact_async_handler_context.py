import asyncio
import pytest
from pydantic import BaseModel,ValidationError
from pyweb.queue_handler_typed_validation import async_exact_handler

class Payload(BaseModel):
    id:int

def test_async_exact_context():
    calls=[]
    async def handler(payload,context):
        calls.append(payload.id)
        return context
    callback=async_exact_handler(Payload,handler,with_context=True)
    with pytest.raises(ValueError):asyncio.run(callback({"id":1,"unknown":True},"ctx"))
    with pytest.raises(ValidationError):asyncio.run(callback({"id":"1"},"ctx"))
    assert not calls
    assert asyncio.run(callback({"id":1},"ctx"))=="ctx"
    assert calls==[1]
