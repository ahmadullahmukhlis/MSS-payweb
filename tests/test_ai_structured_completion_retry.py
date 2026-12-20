import pytest
from pydantic import BaseModel,ConfigDict
from pyweb.ai_structured_completion_retry import complete_with_retry,InvalidCompletion
class Schema(BaseModel):
    model_config=ConfigDict(extra='forbid')
    value:int
class Provider:
    def __init__(self,*responses): self.responses=iter(responses);self.calls=[]
    def complete(self,messages):
        self.calls.append(messages)
        result=next(self.responses)
        if isinstance(result,Exception): raise result
        return result
MESSAGES=[{'role':'user','content':'Return a number'}]
def run(p,**kw): return complete_with_retry(p,MESSAGES,Schema,**kw)

def test_first_success():
    p=Provider('{"value":1}')
    assert run(p).value==1 and len(p.calls)==1

def test_retry_json():
    p=Provider('bad','{"value":2}')
    assert run(p).value==2 and len(p.calls)==2

def test_retry_type():
    assert run(Provider('{"value":"2"}','{"value":2}')).value==2

def test_retry_extra():
    assert run(Provider('{"value":2,"x":1}','{"value":2}')).value==2

def test_exhausted():
    with pytest.raises(ValueError): run(Provider('bad','bad'))

def test_attempt_limit():
    p=Provider('bad','{"value":2}')
    with pytest.raises(ValueError): run(p,attempts=1)
    assert len(p.calls)==1

def test_transport_error():
    p=Provider(RuntimeError('transport'))
    with pytest.raises(RuntimeError): run(p)
    assert len(p.calls)==1

def test_provider_value_error():
    p=Provider(ValueError('transport'))
    with pytest.raises(InvalidCompletion): run(p)
    assert len(p.calls)==1

def test_oversized_result():
    with pytest.raises(InvalidCompletion): run(Provider('x'*10),max_bytes=2)

def test_invalid_attempts():
    with pytest.raises(ValueError): run(Provider(),attempts=0)
