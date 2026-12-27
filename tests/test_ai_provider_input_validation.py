import pytest
from pyweb.ai import OpenAICompatible

@pytest.mark.parametrize("model,embedding", [(None,None),(" ",None),("x"*257,None),("chat"," "),("chat",True)])
def test_model_validation(model,embedding):
    with pytest.raises(ValueError): OpenAICompatible("https://example.com","key",model,embedding)

@pytest.mark.parametrize("value",[None," ","é"*524289])
def test_embedding_validation(value):
    provider=OpenAICompatible("https://example.com","key","chat","embed",client=object())
    with pytest.raises(ValueError): provider.embed(value)
