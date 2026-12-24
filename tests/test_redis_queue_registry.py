from types import SimpleNamespace
from unittest.mock import Mock
import pytest
from pyweb.redis_queue_registry import RedisQueueSettings,RedisQueueRegistry

def settings(**opts):
    return RedisQueueSettings(**{"url":"rediss://user:secret@example.org:6379/1",**opts})

def test_env_parse():
    s=RedisQueueSettings.from_mapping({"PYWEB_REDIS_QUEUE_URL":"redis://localhost/0",
        "PYWEB_REDIS_QUEUE_NAMES":"mail, reports","PYWEB_REDIS_QUEUE_ATTEMPTS":"5"})
    assert s.names==("mail","reports") and s.max_attempts==5

def test_secret_redaction():
    s=settings()
    assert "secret" not in repr(s) and "example.org" not in str(s.public_snapshot())
    assert s.public_snapshot()["tls"]

def test_bad_urls():
    for url in ("http://host","redis://","redis://host?ssl_cert_reqs=none","redis://host/abc","redis://host:99999"):
        with pytest.raises(ValueError):settings(url=url)

def test_invalid_names():
    for names in (("a","a"),("bad{name}",),()):
        with pytest.raises(ValueError):settings(names=names)

def test_strict_numeric_config():
    with pytest.raises(ValueError):settings(max_attempts=True)
    with pytest.raises(ValueError):RedisQueueSettings.from_mapping({"PYWEB_REDIS_QUEUE_URL":"redis://host","PYWEB_REDIS_QUEUE_LEASE":"1.5"})

def test_named_queues_share_client_not_keys():
    client=Mock()
    r=RedisQueueRegistry(settings(names=("a","b")),{"a":{"mail":lambda *a:None},"b":{}},client=client)
    a,b=r.get("a"),r.get("b")
    assert a.client is b.client is client and a.keys!=b.keys
    assert "mail" in a.handlers and not b.handlers

def test_handler_preflight():
    client=Mock()
    with pytest.raises(TypeError):RedisQueueRegistry(settings(),{"default":{"mail":False}},client=client)
    assert client.mock_calls==[]

def test_inventory_snapshot_and_attach():
    handlers={"default":{"mail":lambda *a:None}}
    r=RedisQueueRegistry(settings(),handlers,client=Mock())
    handlers["default"].clear()
    target=r.attach(SimpleNamespace())
    assert "mail" in target.redis_queues["default"].handlers
    with pytest.raises(TypeError):target.redis_queues["other"]=None
    with pytest.raises(ValueError):r.attach(target)

def test_external_client_not_closed():
    client=Mock()
    with RedisQueueRegistry(settings(),{"default":{}},client=client) as r:
        assert r.get().client is client
    client.close.assert_not_called()
    with pytest.raises(RuntimeError):r.get()

def test_explicit_inventory_required():
    with pytest.raises(ValueError):RedisQueueRegistry(settings(names=("a","b")),{"a":{}},client=Mock())
