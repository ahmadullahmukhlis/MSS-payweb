import asyncio
import pytest
from pyweb.http_correlation_context import run_correlated,run_correlated_async,current_request_id,correlation_scope

def test_context_restoration():
    async def callback():return current_request_id()
    with correlation_scope("outer"):
        with pytest.raises(TypeError):run_correlated(callback,correlation_id="inner")
        assert current_request_id()=="outer"
        assert asyncio.run(run_correlated_async(callback,correlation_id="inner"))=="inner"
        assert asyncio.run(run_correlated_async(current_request_id,correlation_id="sync"))=="sync"
        assert current_request_id()=="outer"
    assert current_request_id() is None
