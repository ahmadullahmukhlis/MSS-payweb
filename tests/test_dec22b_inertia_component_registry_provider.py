import pytest
from pyweb.inertia_component_registry_provider import *
class I:
    def render(self,request,name,props,**options):return name,props
P=Pages(I(),["A","B"])
R={"/a":{"component":"A","required":["id"]}}
def test_contract():assert page_route_contract(P,R)["/a"]["required"]==("id",)
def test_component():assert page_route_component(P,R,"/a")=="A"
def test_props():
    with pytest.raises(ValueError):page_route_props(P,R,"/a",{})
def test_render():assert page_route_render(P,R,"/a",None,{"id":1},authorize=lambda *_:True)==("A",{"id":1})
def test_loader():
    with pytest.raises(PermissionError):page_route_loader(P,R,"/a",lambda _:pytest.fail("loaded"),lambda *_:False)(None)
def test_inventory():assert page_route_inventory(P,R)["A"]==("/a",)
def test_unused():assert page_route_unused(P,R)==("B",)
def test_coverage():
    with pytest.raises(ValueError):page_route_require_coverage(P,R)
def test_changes():assert page_route_changes(P,R,R)["changed"]==()
def test_report():assert page_route_report(P,R)["required_props"]==1
