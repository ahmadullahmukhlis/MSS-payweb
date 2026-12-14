import httpx
import pytest

from pyweb.ai import OpenAICompatible


@pytest.mark.parametrize('url', [
    'https://user:password@example.org/v1',
    'https://example.org/v1?x=1',
    'https://example.org/v1#fragment',
    'https://',
    'https://example.org:0',
    'https://example.org:99999',
    'https://example.org\\bad',
    'http://localhost.example.org:8000',
])
def test_invalid_provider_origin(url):
    with pytest.raises(ValueError):
        OpenAICompatible(url, 'synthetic-key', 'model')


@pytest.mark.parametrize('credential', ['', None, 'a b', 'a\nB', 'a\x7f'])
def test_invalid_provider_credential(credential):
    with pytest.raises(ValueError):
        OpenAICompatible('https://example.org/v1', credential, 'model')


def test_provider_does_not_follow_redirect_even_on_injected_client():
    calls = []
    def handler(request):
        calls.append(request)
        return httpx.Response(307, headers={'Location': 'https://other.example/v1'})
    with httpx.Client(transport=httpx.MockTransport(handler),
                      follow_redirects=True) as client:
        provider = OpenAICompatible('https://example.org/v1', 'synthetic-key',
                                    'model', client=client)
        with pytest.raises(httpx.HTTPStatusError):
            provider.complete([])
    assert len(calls) == 1
    assert calls[0].url.host == 'example.org'
    assert calls[0].headers['authorization'] == 'Bearer synthetic-key'


def test_valid_loopback_and_https_origins():
    def handler(request):
        assert request.url.path == '/v1/chat/completions'
        return httpx.Response(200, json={'choices': [{'message': {'content': 'ok'}}]})
    with httpx.Client(transport=httpx.MockTransport(handler)) as client:
        for url in ('http://127.0.0.1:8000/v1', 'http://localhost:8000/v1',
                    'https://example.org/v1'):
            assert OpenAICompatible(url, 'synthetic-key', 'model', client=client).complete([]) == 'ok'
