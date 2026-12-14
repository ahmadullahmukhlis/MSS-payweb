import httpx
import pytest

from pyweb.http_client import ServiceHttp


class Chunks(httpx.SyncByteStream):
    def __init__(self, parts):
        self.parts = parts
        self.closed = False

    def __iter__(self):
        yield from self.parts

    def close(self):
        self.closed = True


def test_stream_preserves_options_and_closes_on_exit():
    body = Chunks([b'ab', b'cd'])
    def handle(request):
        assert request.url.path == '/v1/export'
        assert request.url.params['page'] == '2'
        assert request.headers['authorization'] == 'Bearer secret'
        assert request.headers['accept-encoding'] == 'identity'
        assert request.extensions['timeout']['read'] == 3
        return httpx.Response(200, stream=body)
    with httpx.Client(transport=httpx.MockTransport(handle)) as client:
        service = ServiceHttp('https://service.example/v1', client=client)
        with service.with_token('secret').timeout(3).stream(
            '/export', params={'page': 2}, max_bytes=4
        ) as (response, chunks):
            assert response.status_code == 200
            assert next(chunks) == b'ab'
        assert body.closed
        assert not client.is_closed


def test_stream_enforces_actual_bytes_and_closes_after_error():
    body = Chunks([b'abc', b'def'])
    with httpx.Client(transport=httpx.MockTransport(
        lambda _: httpx.Response(200, stream=body)
    )) as client:
        service = ServiceHttp('https://service.example', client=client)
        with pytest.raises(ValueError, match='budget'):
            with service.stream('/export', max_bytes=5) as (_, chunks):
                assert next(chunks) == b'abc'
                next(chunks)
        assert body.closed


@pytest.mark.parametrize('headers', [
    {'Content-Length': '6'}, {'Content-Length': '-1'},
    {'Content-Encoding': 'gzip'},
])
def test_stream_rejects_invalid_metadata(headers):
    body = Chunks([b'abc'])
    with httpx.Client(transport=httpx.MockTransport(
        lambda _: httpx.Response(200, headers=headers, stream=body)
    )) as client:
        with pytest.raises(ValueError):
            with ServiceHttp('https://service.example', client=client).stream(
                '/export', max_bytes=5
            ):
                pytest.fail('invalid metadata accepted')
        assert body.closed


def test_stream_does_not_retry_or_follow_redirects():
    requests = []
    def handle(request):
        requests.append(request)
        return httpx.Response(302, headers={'Location': 'https://other.example'},
                              stream=Chunks([]))
    with httpx.Client(transport=httpx.MockTransport(handle),
                      follow_redirects=True) as client:
        service = ServiceHttp('https://service.example', client=client).retry(5)
        with service.stream('/export') as (response, chunks):
            assert response.status_code == 302
            assert list(chunks) == []
        assert len(requests) == 1
        with pytest.raises(ValueError):
            with service.stream('//other.example'):
                pass
        with pytest.raises(ValueError):
            with service.stream('/export', max_bytes=True):
                pass
        assert len(requests) == 1
