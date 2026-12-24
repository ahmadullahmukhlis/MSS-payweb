import asyncio
from datetime import datetime, timezone
import httpx
import pytest
from pyweb.http_retry_policy import RetryPolicy


def execute(statuses, *, policy=None, method="GET", headers=None, **options):
    async def run():
        responses = [httpx.Response(code, headers=headers) for code in statuses]
        sent, waits = [], []
        async def send():
            response = responses[len(sent)]
            sent.append(response)
            return response
        async def wait(delay):
            waits.append(delay)
        result = await (policy or RetryPolicy()).execute_async(method, send, wait=wait, **options)
        return result.status_code, len(sent), waits
    return asyncio.run(run())


def test_async_retries_and_exponential_wait():
    assert execute([503, 503, 200]) == (200, 3, [0.25, 0.5])


def test_async_unsafe_method_is_not_retried():
    assert execute([503], method="POST") == (503, 1, [])


def test_async_nonretryable_status():
    assert execute([404]) == (404, 1, [])


def test_async_total_wait_budget():
    assert execute([503, 503], max_wait=0.5) == (503, 2, [0.25])


def test_async_retry_after_date():
    assert execute([503, 200], policy=RetryPolicy(respect_retry_after=True),
                   headers={"Retry-After": "Thu, 24 Dec 2026 00:00:03 GMT"},
                   now=datetime(2026, 12, 24, tzinfo=timezone.utc)) == (200, 2, [3])


def test_async_does_not_retry_earlier_than_server_delay():
    assert execute([429], policy=RetryPolicy(respect_retry_after=True),
                   headers={"Retry-After": "120"}) == (429, 1, [])


def test_async_ambiguous_retry_after_is_not_retried():
    assert execute([429], policy=RetryPolicy(respect_retry_after=True),
                   headers=[("Retry-After", "1"), ("Retry-After", "2")]) == (429, 1, [])


def test_async_deadline():
    async def run():
        async def send():
            await asyncio.sleep(10)
        with pytest.raises(TimeoutError):
            await RetryPolicy().execute_async("GET", send, deadline_seconds=0.001)
    asyncio.run(run())


def test_async_closes_intermediate_but_not_final_stream():
    class Stream(httpx.AsyncByteStream):
        async def __aiter__(self):
            yield b"content"
    async def run():
        first = httpx.Response(503, stream=Stream())
        last = httpx.Response(200, stream=Stream())
        responses = iter([first, last])
        async def send():
            return next(responses)
        async def wait(delay):
            assert first.is_closed
        assert await RetryPolicy().execute_async("GET", send, wait=wait) is last
        assert not last.is_closed
        await last.aclose()
    asyncio.run(run())


def test_async_invalid_budget_precedes_send():
    with pytest.raises(ValueError):
        execute([200], max_wait=-1)
