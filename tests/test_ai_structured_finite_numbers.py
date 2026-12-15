import pytest
from pydantic import BaseModel,ConfigDict
from pyweb.ai_structured import StructuredProvider
class Result(BaseModel):
    model_config=ConfigDict(extra="forbid")
    value:float
class Fake(StructuredProvider):
    def __init__(self,raw):self.raw=raw;self.model="test"
    def _post(self,path,data):
        return {"choices":[{"finish_reason":"stop","message":{"content":self.raw}}]}
@pytest.mark.parametrize("raw",['{"value":1e999}','{"value":-1e999}','{"value":NaN}'])
def test_nonfinite_numbers_rejected_even_with_permissive_schema(raw):
    with pytest.raises(ValueError):Fake(raw).generate([{"role":"user","content":"number"}],Result)
def test_finite_numbers_supported():
    assert Fake('{"value":1.5}').generate([{"role":"user","content":"number"}],Result).value==1.5
