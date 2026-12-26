import asyncio
import httpx
import pytest
from pyweb.http_client_async import AsyncServiceHttp
from pyweb.http_retry_policy import RetryPolicy


def policy(**options):
    return RetryPolicy(delay=0, maximum_delay=0, **options)


async def send(statuses, method="GET", **options):
    requests = []
    async def transport(request):
        requests.append(request)
        return httpx.Response(statuses[min(len(requests)-1, len(statuses)-1)], request=request)
    async with httpx.AsyncClient(transport=httpx.MockTransport(transport)) as client:
        service = AsyncServiceHttp("https://example.com", client=client, headers={"X-Test": "retained"})
        response = await service.retry_request(method, "/items", **options)
        assert not client.is_closed
        return response.status_code, requests


def run(*args, **options):
    return asyncio.run(send(*args, **options))


def test_safe_retry():
    code, rows = run([503, 200], policy=policy())
    assert code == 200 and len(rows) == 2


def test_retry_attempt_cap():
    code, rows = run([503], policy=policy(attempts=2))
    assert code == 503 and len(rows) == 2


def test_default_mutation_not_retried():
    code, rows = run([503, 200], "POST", policy=policy(), json={"x": 1})
    assert code == 503 and len(rows) == 1


def test_mutation_retry_key_required():
    with pytest.raises(ValueError):
        run([503], "POST", policy=policy(methods={"POST"}), json={"x": 1})


def test_mutation_replay():
    code, rows = run([503, 200], "POST", policy=policy(methods={"POST"}),
                     json={"x": 1}, idempotency_key="order-1", params={"page": "2"})
    assert code == 200 and len(rows) == 2
    assert all(row.content == b'{"x":1}' for row in rows)
    assert all(row.headers["Idempotency-Key"] == "order-1" for row in rows)
    assert all(row.headers["X-Test"] == "retained" for row in rows)
    assert all(row.url.params["page"] == "2" for row in rows)


def test_no_stream_replay():
    with pytest.raises(TypeError):
        run([200], "POST", content=iter([b"x"]))


def test_body_limit():
    with pytest.raises(ValueError):
        run([200], "POST", content=b"long", max_body=2)


def test_safe_body_denied():
    with pytest.raises(ValueError):
        run([200], json={"x": 1})


def test_invalid_key():
    with pytest.raises(ValueError):
        run([200], "POST", idempotency_key="bad key")


def test_non_retry_status():
    code, rows = run([400, 200], policy=policy())
    assert code == 400 and len(rows) == 1
