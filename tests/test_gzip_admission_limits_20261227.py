import asyncio
import gzip
from itertools import repeat

import pytest

from pyweb.http_gzip_request_middleware import GzipRequestMiddleware, decode_gzip_body, normalize_methods


def run_request(messages, headers=None, **options):
    async def run():
        sent, called = [], []
        iterator = iter(messages)

        async def receive():
            value = next(iterator)
            if value is None:
                await asyncio.sleep(1)
            return value

        async def send(message):
            sent.append(message)

        async def app(scope, receive, send):
            called.append((scope, (await receive())["body"]))

        scope = {"type": "http", "method": "POST", "headers":
                 [(b"content-encoding", b"gzip")] if headers is None else headers}
        await GzipRequestMiddleware(app, **options)(scope, receive, send)
        return sent, called
    return asyncio.run(run())


def message(body, more=False):
    return {"type": "http.request", "body": body, "more_body": more}


def status(sent):
    return sent[0]["status"]


def test_decoded_budget_is_413():
    sent, called = run_request([message(gzip.compress(b"x" * 50))], max_decoded=10)
    assert status(sent) == 413
    assert not called
    with pytest.raises(ValueError):
        decode_gzip_body(gzip.compress(b"x" * 50), 100, 10)


def test_encoded_budget_is_413():
    sent, called = run_request([message(gzip.compress(b"x"))], max_encoded=5)
    assert status(sent) == 413 and not called


@pytest.mark.parametrize("raw", [b"", b"not gzip", b"\x1f\x8b"])
def test_invalid_framing_is_400(raw):
    sent, called = run_request([message(raw)])
    assert status(sent) == 400 and not called


def test_valid_empty_member():
    _, called = run_request([message(gzip.compress(b""))])
    assert called[0][1] == b""


def test_message_limit():
    sent, called = run_request([message(b"", True)], max_messages=1)
    assert status(sent) == 413 and not called


def test_timeout():
    sent, called = run_request([None], timeout=0.01)
    assert status(sent) == 408 and not called


def test_transfer_encoding_removed_on_replay():
    headers = [(b"content-encoding", b"gzip"), (b"transfer-encoding", b"chunked"),
               (b"x-test", b"yes")]
    _, called = run_request([message(gzip.compress(b"hello"))], headers)
    assert called[0][0]["headers"] == [(b"x-test", b"yes"), (b"content-length", b"5")]
    assert called[0][1] == b"hello"


def test_bounded_method_inventory():
    with pytest.raises(ValueError):
        normalize_methods(repeat("POST"))
