import pytest
from pydantic import BaseModel,ConfigDict
from pyweb.ai_structured import StructuredProvider
class Output(BaseModel):
    model_config=ConfigDict(extra="forbid")
    count:int
class Provider(StructuredProvider):
    def __init__(self,result):self.model="test";self.result=result
    def _post(self,*args):return self.result
@pytest.mark.parametrize("result",[None,[],{"choices":[None]},{"choices":[{"finish_reason":"stop","message":None}]},{"choices":[{"finish_reason":"stop","message":{"content":"["*2000+"0"+"]"*2000}}]}])
def test_invalid_envelope_fails_closed(result):
    with pytest.raises(ValueError):Provider(result).generate([{"role":"user","content":"Count"}],Output)
def test_valid_response():
    p=Provider({"choices":[{"finish_reason":"stop","message":{"content":"{\"count\":1}"}}]})
    assert p.generate([{"role":"user","content":"Count"}],Output).count==1
