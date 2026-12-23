import pytest
from pydantic import BaseModel,ConfigDict
from pyweb.ai_structured import *
class Output(BaseModel):
    model_config=ConfigDict(extra="forbid")
    count:int

def test_limits():
    assert structured_limits(max_depth=1)[1]==1
def test_schema():
    assert structured_schema(Output) is Output
def test_document():
    assert structured_document('{"a":1}')=={"a":1}
    with pytest.raises(ValueError): structured_document('{"a":1,"a":2}')
    with pytest.raises(ValueError): structured_document('[[1]]',max_depth=1)
def test_parse():
    assert structured_parse('{"count":1}',Output).count==1
    with pytest.raises(ValueError): structured_parse('{"count":"1"}',Output)
def response():
    return {"choices":[{"finish_reason":"stop","message":{"content":'{"count":1}'}}]}
def test_response_text():
    assert structured_response_text(response())=='{"count":1}'
    with pytest.raises(ValueError): structured_response_text({"choices":[]})
def test_response_parse():
    assert structured_parse_response(response(),Output).count==1
def test_batch():
    assert [v.count for v in structured_parse_batch(['{"count":1}','{"count":2}'],Output)]==[1,2]
def test_export():
    assert structured_export(Output(count=1),Output)=={"count":1}
def test_contract():
    assert structured_output_contract(Output)["additionalProperties"] is False
def test_generate():
    class Provider(StructuredProvider):
        def __init__(self): pass
        def generate(self,*a,**k): return Output(count=1)
    assert structured_generate_checked(Provider(),[],Output).count==1
