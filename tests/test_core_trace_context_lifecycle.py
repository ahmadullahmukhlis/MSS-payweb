import asyncio
import pytest
from starlette.responses import Response
from pyweb.http_trace_context import *
def test_require():
    with pytest.raises(LookupError):require_trace()
def test_child():
    with trace_scope() as root:
        with trace_child_scope() as child:assert child.parent_id==root.span_id
        assert current_trace()==root
def test_sync():
    assert run_traced(require_trace) is not None
    assert current_trace() is None
def test_async():
    async def callback():return require_trace()
    assert asyncio.run(run_traced_async(callback)) is not None
def test_response():
    with trace_scope() as ctx:assert trace_response(Response()).headers["traceparent"]==trace_format(ctx)
