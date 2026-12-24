from decimal import Decimal
import pytest
from pyweb.orm_attribute_cast_registry import CastRegistry,AttributeCasts

def test_cast_rejects_async_and_registry_is_copied():
    async def convert(value):return value
    with pytest.raises(TypeError):CastRegistry({"x":convert}).cast({"x":1})
    registry={"x":int}
    c=CastRegistry(registry)
    registry["x"]=str
    assert c.cast({"x":"2","unknown":None})=={"x":2,"unknown":None}

def test_batch_preflights_all_rows():
    calls=[]
    c=CastRegistry({"x":lambda value:calls.append(value) or value})
    with pytest.raises(ValueError):c.cast_batch([{"x":1},{"unknown":2}])
    assert calls==[]
    later={"x":2}
    def mutate(value):
        later["x"]=99
        return value
    assert CastRegistry({"x":mutate}).cast_batch([{"x":1},later])==({"x":1},{"x":2})

def test_paired_conversions_and_null_policy():
    c=AttributeCasts({"amount":Decimal,"age":int},{"amount":str,"age":str},nullable=["age"])
    data=c.decode({"amount":"12.50","age":None},required=["amount"])
    assert data=={"amount":Decimal("12.50"),"age":None}
    assert c.encode(data)=={"amount":"12.50","age":None}
    with pytest.raises(ValueError):c.decode({"amount":None})
    with pytest.raises(ValueError):c.encode({"age":None},required=["amount"])
    with pytest.raises(ValueError):c.decode({"foreign":1})

def test_mismatched_cast_contract_and_null_output():
    with pytest.raises(ValueError):AttributeCasts({"a":int},{"b":str})
    c=AttributeCasts({"a":lambda v:None},{"a":str})
    with pytest.raises(ValueError):c.decode({"a":1})
