import pytest
from pyweb.ai_provider_chat_message_validation import ChatContract
def test_contract():
    class Provider:
        def complete(self,messages):return "ok"
    provider=ChatContract(Provider(),max_bytes=4)
    assert provider.complete([{"role":"user","content":"test"}])=="ok"
    with pytest.raises(ValueError):provider.complete([{"role":"tool","content":"test"}])
    with pytest.raises(ValueError):provider.complete([{"role":"user","content":"longer"}])
