import json,httpx,pytest
from pydantic import BaseModel,ConfigDict
from pyweb.ai_structured import StructuredProvider
class Result(BaseModel):
    model_config=ConfigDict(extra="forbid")
    count:int
def test_strict_output_and_duplicate_keys():
    content=['{"count":3}']
    def provider(req):
        body=json.loads(req.content)
        assert body["response_format"]["json_schema"]["strict"] is True
        return httpx.Response(200,json={"choices":[{"finish_reason":"stop","message":{"content":content[0]}}]})
    with httpx.Client(transport=httpx.MockTransport(provider)) as client:
        service=StructuredProvider("https://example.test/v1","key","model",client=client)
        messages=[{"role":"user","content":"Count"}]
        assert service.generate(messages,Result).count==3
        for raw in ('{"count":"3"}','{"count":1,"count":2}','{"count":3,"secret":1}'):
            content[0]=raw
            with pytest.raises(ValueError):service.generate(messages,Result)
