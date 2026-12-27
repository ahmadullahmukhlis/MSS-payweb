import pytest
from pyweb.ai import OpenAICompatible
@pytest.mark.parametrize("value",[None," ","\ud800","é"*524289])
def test_invalid_response(monkeypatch,value):
    p=OpenAICompatible("https://example.com","key","chat",client=object())
    monkeypatch.setattr(p,"_post",lambda *a:{"choices":[{"message":{"content":value}}]})
    with pytest.raises(ValueError):p.complete([{"role":"user","content":"q"}])
