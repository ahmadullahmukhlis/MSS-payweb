import asyncio
import pytest
from pyweb.http_request_size_limit import content_length, read_checked_body, StrictRequestSizeLimit


@pytest.mark.parametrize("headers", [
    [(b"content-length", b"1"), (b"Content-Length", b"1")],
    [(b"content-length", b"1"), (b"transfer-encoding", b"chunked")],
    [(b"content-length", b"1,1")],
    [(b"content-length", b"+1")],
    [(b"content-length", b"")],
    [("content-length", b"1")],
    [(b"x",)],
    [(b"x", b"1")] * 1025,
    [(b"x", b"a" * 65536)],
])
def test_framing_rejection(headers):
    with pytest.raises(ValueError):
        content_length(headers)


def run(messages, headers=(), **limits):
    pending = iter(messages)
    async def receive():
        return next(pending)
    return asyncio.run(read_checked_body({"headers": headers}, receive, max_bytes=8, **limits))


def test_single_pass_header_iterator():
    assert run([{"type": "http.request", "body": b"abc"}],
               iter([(b"content-length", b"3")])) == b"abc"


def test_truncated_single_pass_header_iterator():
    with pytest.raises(ValueError, match="mismatch"):
        run([{"type": "http.request", "body": b"a"}],
            iter([(b"content-length", b"3")]))


@pytest.mark.parametrize("message", [{}, None, {"type":"http.request","more_body":"false"}])
def test_malformed_message(message):
    with pytest.raises(ValueError):
        run([message])


def test_disconnect_is_not_a_body():
    assert run([{"type": "http.disconnect"}]) is None


def test_invalid_framing_rejected_before_receive_and_not_cached():
    async def execute():
        sent = []
        async def forbidden(*args):
            pytest.fail("Request must not be consumed or dispatched")
        async def send(message):
            sent.append(message)
        await StrictRequestSizeLimit(forbidden)(
            {"type":"http","headers":[(b"content-length",b"1"),(b"transfer-encoding",b"chunked")]},
            forbidden, send)
        assert sent[0]["status"] == 400
        assert (b"cache-control", b"no-store") in sent[0]["headers"]
    asyncio.run(execute())
