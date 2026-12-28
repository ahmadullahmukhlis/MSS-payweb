import json

import httpx
import pytest

from pyweb.ai_provider_credential_origin_policy import checked_provider


def test_provider():
    with pytest.raises(ValueError):
        checked_provider("https://example.org.evil.test/v1", "synthetic", "model",
                         allowed_origins=["https://example.org"])
    requests = []

    def respond(request):
        requests.append(request)
        assert request.url.scheme == "https"
        assert request.url.host == "example.org"
        assert request.headers["Authorization"] == "Bearer synthetic"
        assert json.loads(request.content)["messages"] == [{"role": "user", "content": "hello"}]
        return httpx.Response(200, json={"choices": [{"message": {"content": "ok"}}]})

    with httpx.Client(transport=httpx.MockTransport(respond)) as client:
        provider = checked_provider("https://example.org/v1", "synthetic", "model",
                                    allowed_origins=["https://example.org"], client=client)
        with pytest.raises(ValueError, match="Invalid completion message count"):
            provider.complete([])
        assert requests == []
        assert provider.complete([{"role": "user", "content": "hello"}]) == "ok"
        assert len(requests) == 1
