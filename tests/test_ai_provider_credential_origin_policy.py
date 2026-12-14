import pytest,httpx
from pyweb.ai_provider_credential_origin_policy import checked_provider
def test_provider():
    with pytest.raises(ValueError):checked_provider("https://example.org.evil.test/v1","synthetic","model",allowed_origins=["https://example.org"])
    with httpx.Client(transport=httpx.MockTransport(lambda r:httpx.Response(200,json={"choices":[{"message":{"content":"ok"}}]}))) as client:
        provider=checked_provider("https://example.org/v1","synthetic","model",allowed_origins=["https://example.org"],client=client)
        assert provider.complete([])=="ok"
