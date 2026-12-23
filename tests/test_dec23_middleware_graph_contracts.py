import pytest
from pyweb.middleware_registry import (
 MiddlewareRegistry,middleware_clone,middleware_duplicate_report,middleware_require_unique,
 middleware_unused,middleware_group_depth,middleware_transitive_groups,middleware_registry_compare,
 middleware_registry_merge,middleware_without_unused,middleware_group_plan)

def factory(app): return app

def test_graph():
    r=MiddlewareRegistry().register("a",factory).register("b",factory).register("c",factory)
    r.group("inner",["a","b"]).group("outer",["inner","a"])
    assert middleware_clone(r).catalog()==r.catalog()
    assert middleware_duplicate_report(r,["outer"])=={"a":2}
    with pytest.raises(ValueError): middleware_require_unique(r,["outer"])
    assert middleware_unused(r,["outer"])==("c",)
    assert middleware_group_depth(r,"outer")==2
    assert middleware_transitive_groups(r,"outer")==("outer","inner")
    assert middleware_registry_compare(r,middleware_clone(r))["added"]==()
    other=MiddlewareRegistry().register("d",factory)
    assert "d" in middleware_registry_merge(r,other).names()
    assert middleware_without_unused(r,["outer"]).names()==("a","b")
    plan=middleware_group_plan(r,{"outer":["inner"]})
    assert plan.expand(["outer"])==("a","b")
    assert r.expand(["outer"])==("a","b","a")
