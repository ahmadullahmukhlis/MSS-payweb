import asyncio
import pytest
from fastapi import Depends, FastAPI, HTTPException
from fastapi.testclient import TestClient

from pyweb.async_named_rate_limits import AsyncNamedRateLimits


class Limiter:
    def __init__(self, result=True):
        self.result = result
        self.keys = []

    async def allow(self, key):
        self.keys.append(key)
        if isinstance(self.result, Exception):
            raise self.result
        return self.result


async def identity(request):
    return "private-user"


def setup(result=True, **options):
    limiter = Limiter(result)
    rates = AsyncNamedRateLimits(**options)
    rates.register("api", limiter, identity)
    return rates, limiter


def test_async_decision_hides_identity():
    rates, limiter = setup()
    assert asyncio.run(rates.decision_async("api", "secret")) == {"allowed": True, "namespace": "api"}
    assert limiter.keys[0].startswith("api:") and "secret" not in limiter.keys[0]


def test_sync_backend():
    class Sync:
        def allow(self, key):
            return True
    rates = AsyncNamedRateLimits().register("api", Sync(), identity)
    assert asyncio.run(rates.require_async("api", "user"))


def test_denial_retry_after():
    rates, _ = setup(False, retry_after=12)
    with pytest.raises(HTTPException) as error:
        asyncio.run(rates.require_async("api", "user"))
    assert error.value.status_code == 429 and error.value.headers["Retry-After"] == "12"


def test_backend_failure_is_private():
    rates, _ = setup(RuntimeError("private database details"))
    with pytest.raises(HTTPException) as error:
        asyncio.run(rates.require_async("api", "user"))
    assert error.value.status_code == 503 and "private" not in error.value.detail


def test_non_boolean_backend():
    rates, _ = setup(1)
    with pytest.raises(HTTPException) as error:
        asyncio.run(rates.require_async("api", "user"))
    assert error.value.status_code == 503


def test_invalid_identity_no_permit():
    rates, limiter = setup()
    with pytest.raises(HTTPException) as error:
        asyncio.run(rates.require_async("api", ""))
    assert error.value.status_code == 400 and not limiter.keys


def test_dependency():
    rates, _ = setup()
    app = FastAPI()
    @app.get("/", dependencies=[Depends(rates.dependency("api"))])
    def root():
        return {"ok": True}
    assert TestClient(app).get("/").json() == {"ok": True}


def test_multiple_identities_preflight():
    rates, limiter = setup()
    rates.register("other", Limiter(), lambda request: "")
    app = FastAPI()
    @app.get("/", dependencies=[Depends(rates.dependencies(["api", "other"]))])
    def root():
        return {"ok": True}
    assert TestClient(app).get("/").status_code == 400 and not limiter.keys


def test_batch_decisions_and_preflight():
    rates, limiter = setup()
    rates.register("other", Limiter(False), identity)
    with pytest.raises(ValueError):
        asyncio.run(rates.decisions_async({"api": "user", "other": ""}))
    assert not limiter.keys
    assert asyncio.run(rates.decisions_async({"api": "user", "other": "user"}))["other"]["allowed"] is False


def test_clone_and_configuration():
    rates, _ = setup(retry_after=30)
    clone = rates.clone()
    assert clone.retry_after == 30 and clone.names() == ("api",)
    clone.forget("api")
    assert rates.has("api")
    with pytest.raises(ValueError):
        AsyncNamedRateLimits(retry_after=True)
