import asyncio
import threading
import pytest
from pyweb.http_request_id_policy import (
    request_id_select_async,request_id_select,request_id_trusted_middleware,
    correlation_context_middleware,correlation_current,correlation_optional,
)


def scope(headers=None):
    return {"type":"http","state":{},"headers":headers if headers is not None else [(b"x-request-id",b"upstream")]}


def select(s,authorize=None):
    return asyncio.run(request_id_select_async(s,authorize=authorize))


def test_async_trust():
    async def trust(s):return True
    assert select(scope(),trust)=={"id":"upstream","source":"trusted"}


def test_sync_offload():
    main=threading.get_ident()
    assert select(scope(),lambda s:threading.get_ident()!=main)["source"]=="trusted"


def test_sync_returning_awaitable():
    async def trust():return True
    assert select(scope(),lambda s:trust())["source"]=="trusted"


def test_untrusted_and_nonboolean():
    for policy in (None,lambda s:False,lambda s:1):
        assert select(scope(),policy)["source"]=="generated"


def test_failure_falls_back():
    async def trust(s):raise RuntimeError("private")
    assert select(scope(),trust)["source"]=="generated"


def test_invalid_headers_skip_policy():
    for headers in ([(b"x-request-id",b"a b")],[(b"x-request-id",b"a"),(b"x-request-id",b"b")],
                    [(b"x-request-id",b"a"*65)],[None],[(b"x-request-id",b"\xff")]):
        assert select(scope(headers),lambda s:pytest.fail("unexpected trust check"))["source"]=="generated"


def test_header_budget():
    headers=[(b"x-request-id",b"a")]+[(b"x",b"v")]*1000
    assert select(scope(headers),lambda s:True)["source"]=="generated"


def test_sync_selector_closes_unsupported_coroutine():
    async def trust(s):return True
    with pytest.raises(TypeError):request_id_select(scope(),authorize=trust)


def test_middleware_canonical_header_and_scope_copy():
    async def run():
        original=scope();messages=[]
        async def trust(s):return True
        async def app(s,receive,send):
            assert s["state"]=={"request_id":"upstream","request_id_source":"trusted"}
            await send({"type":"http.response.start","status":200,"headers":[(b"X-Request-ID",b"wrong")]})
        async def send(message):messages.append(message)
        await request_id_trusted_middleware(app,authorize=trust)(original,None,send)
        assert original["state"]=={}
        assert messages[0]["headers"]==[(b"x-request-id",b"upstream")]
    asyncio.run(run())


def test_context_restores_after_exception():
    async def run():
        async def trust(s):return True
        async def app(s,receive,send):
            assert correlation_current()=="upstream"
            raise RuntimeError("failed")
        with pytest.raises(RuntimeError):
            await correlation_context_middleware(app,authorize=trust)(scope(),None,None)
        assert correlation_optional() is None
    asyncio.run(run())
