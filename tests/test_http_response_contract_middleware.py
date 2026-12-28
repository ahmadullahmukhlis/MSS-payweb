import asyncio

import pytest
from starlette.applications import Starlette
from starlette.responses import Response
from starlette.routing import Route
from starlette.testclient import TestClient

from pyweb.http_response_contract_middleware import (
    ResponseContractError, ResponseContractMiddleware, install_response_contract,
)


def start(status=200, headers=(), **extra):
    return {"type": "http.response.start", "status": status, "headers": headers, **extra}


def body(data=b"", more=False):
    return {"type": "http.response.body", "body": data, "more_body": more}


def run(messages, *, method="GET", scope_type="http", **limits):
    sent = []

    async def app(scope, receive, send):
        for message in messages:
            await send(message)

    async def send(message):
        sent.append(message)

    asyncio.run(ResponseContractMiddleware(app, **limits)(
        {"type": scope_type, "method": method}, None, send
    ))
    return sent


def test_stream_preserves_messages_and_repeated_cookies():
    headers = [(b"content-length", b"3"), (b"set-cookie", b"a=1"), (b"set-cookie", b"b=2")]
    messages = [start(headers=headers), body(b"a", True), body(b"bc")]
    assert run(messages) == messages


@pytest.mark.parametrize("method,status,headers", [
    ("HEAD", 200, [(b"content-length", b"90")]),
    ("GET", 304, [(b"content-length", b"90")]),
    ("GET", 204, []),
    ("GET", 205, [(b"content-length", b"0")]),
])
def test_bodyless_response_preserves_legal_metadata(method, status, headers):
    assert run([start(status, headers), body()], method=method)[-1] == body()
    with pytest.raises(ResponseContractError, match="forbids"):
        run([start(status, headers), body(b"x")], method=method)


@pytest.mark.parametrize("headers", [
    [(b"content-length", b"1"), (b"Content-Length", b"1")],
    [(b"content-length", b"-1")],
    [(b"content-length", b"1, 1")],
    [(b"transfer-encoding", b"chunked")],
    [(b"x bad", b"value")],
    [(b"x-test", b"bad\r\n")],
    [(b"x-test", b"bad\x00")],
    [(b"x-test", b"bad\x7f")],
])
def test_rejects_invalid_headers(headers):
    with pytest.raises(ResponseContractError):
        run([start(headers=headers), body()])


@pytest.mark.parametrize("messages", [
    [body()],
    [start(), start(), body()],
    [start()],
    [start(), body(b"x", True)],
    [start(), body(), body()],
    [start(103), body()],
    [start(trailers=True), body()],
    [start(), {"type": "http.response.pathsend", "path": "/tmp/a"}],
])
def test_response_state_machine(messages):
    with pytest.raises(ResponseContractError):
        run(messages)


@pytest.mark.parametrize("payload", [b"a", b"abc"])
def test_declared_length_mismatch(payload):
    with pytest.raises(ResponseContractError, match="Content-Length mismatch"):
        run([start(headers=[(b"content-length", b"2")]), body(payload)])


def test_limits():
    with pytest.raises(ResponseContractError, match="header count"):
        run([start(headers=[(b"a", b"1"), (b"b", b"2")]), body()], max_headers=1)
    with pytest.raises(ResponseContractError, match="header budget"):
        run([start(headers=[(b"a", b"12")]), body()], max_header_bytes=2)
    with pytest.raises(ResponseContractError, match="Declared"):
        run([start(headers=[(b"content-length", b"5")]), body()], max_body_bytes=4)
    with pytest.raises(ResponseContractError, match="byte budget"):
        run([start(), body(b"abc", True), body(b"de")], max_body_bytes=4)
    with pytest.raises(ResponseContractError, match="message budget"):
        run([start(), body(more=True), body()], max_body_messages=1)


def test_non_http_passthrough():
    message = {"type": "websocket.accept"}
    assert run([message], scope_type="websocket") == [message]


def test_starlette_installation():
    async def endpoint(request):
        return Response(b"hello")

    app = Starlette(routes=[Route("/", endpoint)])
    assert install_response_contract(app, max_body_bytes=10) is app
    assert TestClient(app).get("/").content == b"hello"


def test_literal_backslash_header_is_not_a_control_character():
    messages = [start(headers=[(b'x-test', b'bad\\r\\n')]), body()]
    assert run(messages) == messages
