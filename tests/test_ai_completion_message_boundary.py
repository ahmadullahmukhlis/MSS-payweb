import pytest
from pyweb.ai import OpenAICompatible

@pytest.mark.parametrize("messages",[[],[{}],[{"role":"invalid","content":"a"}],[{"role":"user","content":None}],[{"role":"user","content":"é"*524289}]])
def test_invalid_messages(messages):
    provider=OpenAICompatible("https://example.com","key","chat",client=object())
    with pytest.raises(ValueError): provider.complete(messages)
