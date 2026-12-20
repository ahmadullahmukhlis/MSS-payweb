import pytest
from pydantic import BaseModel,ValidationError
from pyweb.queue_handler_typed_validation import validated_handler
class Payload(BaseModel):
    quantity:int

def test_validated_payload():
    assert validated_handler(Payload,lambda p:p.quantity)({'quantity':2})==2

def test_legacy_coercion():
    assert validated_handler(Payload,lambda p:p.quantity)({'quantity':'2'})==2

def test_strict_rejection():
    with pytest.raises(ValidationError): validated_handler(Payload,lambda p:p,strict=True)({'quantity':'2'})

def test_strict_valid():
    assert validated_handler(Payload,lambda p:p.quantity,strict=True)({'quantity':2})==2

def test_context_forwarded():
    ctx=object();assert validated_handler(Payload,lambda p,c:c,with_context=True)({'quantity':2},ctx) is ctx

def test_context_typed():
    assert validated_handler(Payload,lambda p,c:p.quantity+c,with_context=True)({'quantity':2},3)==5

def test_invalid_no_call():
    calls=[]
    with pytest.raises(ValidationError): validated_handler(Payload,calls.append)({})
    assert calls==[]

def test_handler_error():
    def fail(p): raise RuntimeError('handler')
    with pytest.raises(RuntimeError,match='handler'): validated_handler(Payload,fail)({'quantity':2})

def test_invalid_schema():
    with pytest.raises(TypeError): validated_handler(dict,lambda p:p)

def test_invalid_mode():
    with pytest.raises(TypeError): validated_handler(Payload,lambda p:p,strict=1)


def test_schema_strict_default():
    from pydantic import ConfigDict
    class StrictPayload(BaseModel):
        model_config=ConfigDict(strict=True)
        quantity:int
    with pytest.raises(ValidationError):
        validated_handler(StrictPayload,lambda p:p)({'quantity':'2'})
