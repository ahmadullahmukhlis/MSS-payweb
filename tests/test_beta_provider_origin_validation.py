import httpx
import pytest

from pyweb.ai_provider_credential_origin_policy import checked_provider


@pytest.mark.parametrize("endpoint, allowed", [
    ("https://example.org:0/v1", ["https://example.org"]),
    ("https://example.org/v1", ["https://example.org:0"]),
    ("https://example.org/v1", ["https://example.org/private"]),
    ("https://example.org/v1", []),
    ("https://example.org/v1", "https://example.org"),
    ("https://example.org/v1", ["https://example.org", "https://example.org:443"]),
    ("https://example.org:8443/v1", ["https://example.org"]),
])
def test_reject_invalid_allowlists_and_origins(endpoint, allowed):
    with pytest.raises(ValueError):
        checked_provider(endpoint, "synthetic", "model", allowed_origins=allowed)


def test_provider_canonical_origin_preserves_endpoint_path():
    def respond(request):
        assert request.url.path == "/v1/chat/completions"
        assert request.url.host == "example.org"
        return httpx.Response(200, json={"choices": [{"message": {"content": "ok"}}]})

    with httpx.Client(transport=httpx.MockTransport(respond)) as client:
        provider = checked_provider("https://example.org:443/v1", "synthetic", "model",
                                    allowed_origins=["https://EXAMPLE.ORG/"], client=client)
        assert provider.complete([{"role": "user", "content": "hello"}]) == "ok"
