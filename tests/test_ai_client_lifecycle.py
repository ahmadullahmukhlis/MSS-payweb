import httpx
from pyweb.ai import OpenAICompatible
def test_borrowed_client_is_not_closed():
    with httpx.Client() as c:
        with OpenAICompatible("https://api.example.test/v1","secret","model",client=c) as provider:
            assert provider.client is c
        assert not c.is_closed
def test_owned_client_closes_on_context_exit():
    with OpenAICompatible("https://api.example.test/v1","secret","model") as provider:
        assert not provider.client.is_closed
    assert provider.client.is_closed
