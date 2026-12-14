import pytest
from pyweb.ai import OpenAICompatible
from pyweb.ai_usage import complete_with_usage,CompletionResult
class Fake(OpenAICompatible):
    def __init__(self):
        self.model="configured";self.row={"model":"served","choices":[{"finish_reason":"stop","message":{"content":"ok"}}],"usage":{"prompt_tokens":5,"completion_tokens":3,"total_tokens":8}}
    def _post(self,path,data):
        assert path=="/chat/completions" and data["n"]==1
        return self.row
def test_usage_is_validated_not_estimated():
    f=Fake();messages=[{"role":"user","content":"hello"}]
    assert complete_with_usage(f,messages)==CompletionResult("ok","served",5,3,8)
    f.row["usage"]["total_tokens"]=9
    with pytest.raises(ValueError):complete_with_usage(f,messages)
    f.row["usage"]["total_tokens"]=8;f.row["choices"][0]["finish_reason"]="length"
    with pytest.raises(ValueError):complete_with_usage(f,messages)
