from itertools import repeat
import pytest
from pyweb.inertia_component_registry_provider import Pages,page_route_loader,render_authorized

class Renderer:
    def render(self,request,name,props,**options):return name,props

@pytest.mark.parametrize("names",["Home",["Home","Home"],[[]],["A"*201]])
def test_invalid_registry(names):
    with pytest.raises(ValueError):Pages(Renderer(),names)

def test_infinite_inventory_bounded():
    with pytest.raises(ValueError):Pages(Renderer(),repeat("Home"))

def test_loader_contract_pinned_at_registration():
    pages=Pages(Renderer(),["A","B"])
    routes={"/a":{"component":"A","required":["id"]}}
    def policy(*args):
        routes["/a"]["component"]="B"
        routes["/a"]["required"].clear()
        return True
    endpoint=page_route_loader(pages,routes,"/a",lambda r:{},policy)
    with pytest.raises(ValueError):endpoint(None)
    routes["/a"]={"component":"A","required":["id"]}
    endpoint=page_route_loader(pages,routes,"/a",lambda r:{"id":1},policy)
    assert endpoint(None)==("A",{"id":1})

def test_async_policy_rejected():
    async def permit(*args):return True
    with pytest.raises(TypeError):render_authorized(Pages(Renderer(),["A"]),None,"A",{},authorize=permit)
