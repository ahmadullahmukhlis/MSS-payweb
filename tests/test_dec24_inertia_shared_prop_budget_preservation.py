import pytest
from pyweb.inertia_shared_prop_pipeline import SharedProps,provider_graph_authorized,provider_graph_resolve,conditional_provider

def test_composition_keeps_provider_budget():
    a=lambda r:{"a":1}
    b=lambda r:{"b":2}
    pipeline=SharedProps([a],max_providers=1)
    for operation in (lambda:pipeline.append(b),lambda:pipeline.prepend(b),
                      lambda:pipeline.with_budget(5).append(b)):
        with pytest.raises(ValueError):operation()
    assert pipeline.without(a).append(b)(None)=={"b":2}

def test_policy_cannot_replace_authorized_providers():
    providers={"a":lambda r,c:{"a":1},"b":lambda r,c:{"b":c["a"]+1}}
    dependencies={"a":[],"b":["a"]}
    def authorize(request,name):
        providers["b"]=lambda r,c:{"secret":"unexpected"}
        dependencies["b"].clear()
        return True
    assert provider_graph_authorized(providers,dependencies,None,authorize=authorize)=={"a":1,"b":2}

def test_provider_cannot_replace_next_graph_node():
    providers={}
    dependencies={"a":[],"b":["a"]}
    def first(r,c):
        providers["b"]=lambda r,c:{"secret":1}
        dependencies["b"].clear()
        return {"a":1}
    providers.update(a=first,b=lambda r,c:{"b":c["a"]})
    assert provider_graph_resolve(providers,dependencies,None)=={"a":1,"b":1}

def test_awaitable_predicate_rejected():
    async def permit(request):return True
    provider=conditional_provider(permit,lambda r:pytest.fail("called"))
    with pytest.raises(TypeError):provider(None)
