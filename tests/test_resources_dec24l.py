from itertools import repeat
import pytest
from pydantic import BaseModel
from pyweb.resources import Resource

class Item(BaseModel):
    id:int

class Items(Resource):
    schema=Item

def test_page_limits_before_projection():
    observed=[]
    class Counting(Items):
        @classmethod
        def item(cls,value):
            observed.append(value)
            return super().item(value)
    consumed=[]
    def rows():
        for i in range(10000):
            consumed.append(i)
            yield {"id":i}
    with pytest.raises(ValueError,match="page size"):
        Counting.from_page({"data":rows(),"total":3,"page":2,"per_page":2,"last_page":2})
    assert consumed==[0,1] and observed==[]

def test_zero_rows_outside_inventory():
    with pytest.raises(ValueError):
        Items.from_page({"data":repeat({"id":1}),"total":0,"page":1,"per_page":20,"last_page":0})
    assert Items.from_page({"data":[],"total":0,"page":1,"per_page":20,"last_page":0})["data"]==[]

def test_fields_iterator_is_bounded():
    with pytest.raises(ValueError):Items.require_fields({"id":1},repeat("id"))
    with pytest.raises(ValueError):Items.require_fields({"id":1},"id")
    assert Items.require_fields({"id":1},iter(["id"]))=={"id":1}

def test_ndjson_is_incremental_and_bounded():
    consumed=[]
    def source():
        for i in range(4):
            consumed.append(i)
            yield {"id":i}
    stream=Items.bounded_ndjson(source(),limit=2)
    assert next(stream).endswith(b"\n") and consumed==[0]
    assert next(stream).endswith(b"\n") and consumed==[0,1]
    with pytest.raises(ValueError,match="limit"):next(stream)
    assert consumed==[0,1,2]

def test_ndjson_byte_limit():
    with pytest.raises(ValueError,match="byte"):
        next(Items.bounded_ndjson([{"id":123}],maximum_bytes=1))
