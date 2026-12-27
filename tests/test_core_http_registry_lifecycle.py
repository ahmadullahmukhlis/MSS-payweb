import pytest
from pyweb.http_client import ServiceHttp
from pyweb.http_client_registry import HttpClients


def test_recursive_factory():
    r = HttpClients()
    r.register("a", lambda:r.client("b"))
    r.register("b", lambda:r.client("a"))
    with pytest.raises(RuntimeError, match="Circular"):
        r.client("a")
    assert r.resolving_names() == ()


def test_failed_factory_retry():
    r = HttpClients()
    attempts = []
    def factory():
        attempts.append(1)
        if len(attempts) == 1:
            raise ValueError("failed")
        return ServiceHttp("https://example.com")
    r.register("a", factory)
    with pytest.raises(ValueError):
        r.client("a")
    with r:
        assert r.client("a") is r.client("a")


def test_sync_factory():
    r = HttpClients()
    async def factory():
        return ServiceHttp("https://example.com")
    r.register("a", factory)
    with pytest.raises(TypeError):
        r.client("a")
    assert not r.resolved("a")


def test_mutation_during_resolution():
    r = HttpClients()
    r.register("a", lambda:r.unregister("a"))
    with pytest.raises(RuntimeError):
        r.client("a")
    assert r.has("a")


def test_context_closes_owned_client():
    r = HttpClients()
    with r:
        r.register("a", lambda:ServiceHttp("https://example.com"))
        client = r.client("a")
    assert client.client.is_closed
    assert not r.resolved("a")
