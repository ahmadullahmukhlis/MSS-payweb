import pytest
from pydantic import BaseModel,ConfigDict
from pyweb.ai_structured_completion_schema import complete_structured
class Output(BaseModel):
    model_config=ConfigDict(extra="forbid")
    count:int
class Provider:
    def __init__(self,raw):self.raw=raw
    def complete(self,messages):return self.raw
def test_completion():
    assert complete_structured(Provider('{"count":2}'),[],Output).count==2
    for raw in ('{"count":"2"}','{"count":1,"count":2}','{"count":2,"other":1}'):
        with pytest.raises(ValueError):complete_structured(Provider(raw),[],Output)
