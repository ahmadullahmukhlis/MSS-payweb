import pytest
from pyweb.event_listener_registry import ListenerRegistry


def test_once_recursive_and_failure():
    r = ListenerRegistry()
    def listener(value):
        assert r.dispatch("x", value) == ()
        raise RuntimeError("failed")
    r.once("x", listener)
    with pytest.raises(RuntimeError):
        r.dispatch("x", 1)
    assert r.dispatch("x", 1) == ()


def test_unless():
    r = ListenerRegistry()
    r.add("x", lambda v:v)
    assert r.dispatch_unless(True, "x", 1) == ()
    assert r.dispatch_unless(False, "x", 1) == (1,)


def test_required():
    r = ListenerRegistry()
    with pytest.raises(LookupError):
        r.dispatch_required("x", None)
    r.add("x", lambda v:v)
    assert r.dispatch_required("x", 1) == (1,)


def test_stop_false():
    r = ListenerRegistry()
    r.add("x", lambda v:0, priority=3)
    r.add("x", lambda v:False, priority=2)
    r.add("x", lambda v:pytest.fail("unexpected listener"))
    assert r.dispatch_until_false("x", None) == (0, False)


def test_sync_dispatch_rejects_async():
    r = ListenerRegistry()
    async def listener(value):
        return value
    r.add("x", listener)
    with pytest.raises(TypeError):
        r.dispatch("x", None)
