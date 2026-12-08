import pytest
from pydantic import BaseModel,ValidationError
from pyweb.queue_handler_typed_validation import validated_handler
class Payload(BaseModel):
    quantity:int
def test_validation():
    calls=[]
    handler=validated_handler(Payload,lambda p:calls.append(p.quantity))
    handler({"quantity":2})
    assert calls==[2]
    with pytest.raises(ValidationError):handler({"quantity":"invalid"})
    assert calls==[2]
