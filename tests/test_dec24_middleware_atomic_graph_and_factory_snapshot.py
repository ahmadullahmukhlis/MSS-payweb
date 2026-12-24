import pytest
from pyweb.middleware_registry import MiddlewareRegistry,middleware_group_plan

def test_composition_uses_pinned_factory_inventory():
    app=lambda *a:None
    registry=MiddlewareRegistry()
    calls=[]
    def first(inner):
        calls.append("original")
        return inner
    def second(inner):
        registry.replace("first",lambda x:pytest.fail("Replaced factory ran"))
        calls.append("second")
        return inner
    registry.register("first",first).register("second",second)
    assert registry.compose(app,["first","second"]) is app
    assert calls==["second","original"]

def test_async_factory_rejected_without_leaking_coroutine():
    async def factory(app):return app
    registry=MiddlewareRegistry().register("async",factory)
    with pytest.raises(TypeError):registry.compose(lambda *a:None,["async"])

def test_atomic_group_plan_checks_final_graph_not_intermediate():
    registry=MiddlewareRegistry().register("auth",lambda x:x)
    registry.group("a",["auth"]).group("b",["a"])
    plan=middleware_group_plan(registry,{"a":["b"],"b":["auth"]})
    assert plan.expand(["a"])==("auth",)
    assert registry.members("a")==("auth",)
    assert registry.members("b")==("a",)

def test_final_cycle_rejected_and_original_preserved():
    registry=MiddlewareRegistry().register("auth",lambda x:x)
    registry.group("a",["auth"]).group("b",["a"])
    with pytest.raises(ValueError,match="cycle"):
        middleware_group_plan(registry,{"a":["b"]})
    assert registry.expand(["b"])==("auth",)
