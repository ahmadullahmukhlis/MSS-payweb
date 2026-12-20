import pytest
from pyweb import queue_handler_typed_validation as m
from pydantic import BaseModel
class Payload(BaseModel):
    count:int
def handler(row):return row.count

def test_validate_schema():
    with pytest.raises(TypeError):m.validate_schema(dict)

def test_parse_job():
    assert m.parse_job(Payload,{"count":1}).count==1

def test_serialize_job():
    assert m.serialize_job(Payload,{"count":1})=={"count":1}

def test_schema_fields():
    assert m.schema_fields(Payload)==("count",)

def test_required_fields():
    assert m.required_fields(Payload)==("count",)

def test_strict_handler():
    with pytest.raises(ValueError):m.strict_handler(Payload,handler)({"count":"1"})

def test_validate_batch():
    assert m.validate_batch(Payload,[{"count":1}])==({"count":1},)

def test_schema_report():
    assert m.schema_report(Payload)["required"]==("count",)

def test_dispatch_typed():
    from types import SimpleNamespace
    q=SimpleNamespace(dispatch=lambda n,p,**kw:p)
    assert m.dispatch_typed(q,"a",Payload,{"count":1})=={"count":1}

def test_register_typed():
    from types import SimpleNamespace
    q=SimpleNamespace(register=lambda n,c:None)
    assert m.register_typed(q,"a",Payload,handler)({"count":2})==2
