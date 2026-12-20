import pytest
from pyweb import events_handler_type_validation as m
import asyncio
from pydantic import BaseModel,ValidationError
class Payload(BaseModel):
    count:int
class Bus:
    def listen(self,n,c):self.callback=c

def test_validate_schema():
    with pytest.raises(TypeError):m.validate_schema(dict)

def test_validate_payload():
    with pytest.raises(ValidationError):m.validate_payload(Payload,{"count":"1"})

def test_dump_payload():
    assert m.dump_payload(Payload,{"count":1})=={"count":1}

def test_validate_batch():
    assert m.validate_batch(Payload,[{"count":1}])[0].count==1

def test_typed_callback():
    assert m.typed_callback(Payload,lambda p:p.count)({"count":2})==2

def test_listen_strict():
    b=Bus();m.listen_strict(b,"a",Payload,lambda p:p.count);assert b.callback({"count":1})==1

def test_async_typed_callback():
    async def handle(p):return p.count+1
    assert asyncio.run(m.async_typed_callback(Payload,handle)({"count":2}))==3

def test_listen_async_validated():
    b=Bus();m.listen_async_validated(b,"a",Payload,lambda p:p.count);assert asyncio.run(b.callback({"count":1}))==1

def test_schema_fields():
    assert m.schema_fields(Payload)==("count",)

def test_required_fields():
    assert m.required_fields(Payload)==("count",)
