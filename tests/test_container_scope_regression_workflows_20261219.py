import pytest
from pyweb import testing_request_scope_isolation as m
def container():
    c=m.Container();c.scoped("request",lambda c:object());c.singleton("shared",lambda c:object());return c

def test_validate_scoped_keys():
    with pytest.raises(ValueError):m.validate_scoped_keys(container(),["shared"])

def test_resolve_stable():
    c=container()
    with c.scope():assert m.resolve_stable(c,["request"])["request"] is c.resolve("request")

def test_assert_distinct_scopes():
    assert m.assert_distinct_scopes(container(),["request"])

def test_assert_nested_scope():
    assert m.assert_nested_scope(container(),["request"])

def test_assert_scope_restored():
    assert m.assert_scope_restored(container(),"request")

def test_assert_requires_scope():
    assert m.assert_requires_scope(container(),"request")

def test_assert_singleton_shared():
    assert m.assert_singleton_shared(container(),"shared")

def test_assert_eviction():
    assert m.assert_eviction(container(),"request")

def test_assert_async_isolation():
    import asyncio
    assert asyncio.run(m.assert_async_isolation(container(),["request"]))

def test_scoped_isolation_report():
    assert m.scoped_isolation_report(container(),["request"])["nested"]
