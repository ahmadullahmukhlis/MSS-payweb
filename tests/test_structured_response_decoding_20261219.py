import pytest
from pyweb import ai_structured_completion_schema as m
from pydantic import BaseModel,ConfigDict
from types import SimpleNamespace
class Record(BaseModel):
    model_config=ConfigDict(extra="forbid",allow_inf_nan=False)
    count:int
def provider(raw):return SimpleNamespace(complete=lambda m:raw)

def test_validate_schema():
    with pytest.raises(TypeError):m.validate_schema(dict)

def test_schema_bytes():
    assert b"count" in m.schema_bytes(Record)

def test_decode_object():
    with pytest.raises(ValueError):m.decode_object('{"x":1e999}')

def test_decode_structured():
    assert m.decode_structured('{"count":1}',Record).count==1

def test_encode_structured():
    assert m.encode_structured(Record(count=2))=='{"count": 2}'

def test_schema_message():
    assert m.schema_message(Record)["role"]=="system"

def test_prepare_messages():
    assert len(m.prepare_messages(Record,[{"role":"user","content":"q"}]))==2

def test_complete_checked():
    assert m.complete_checked(provider('{"count":1}'),[{"role":"user","content":"q"}],Record).count==1

def test_completion_report():
    assert m.completion_report('{"count":1}',Record)["fields"]==("count",)

def test_decode_batch():
    assert m.decode_batch(['{"count":1}'],Record)[0].count==1
