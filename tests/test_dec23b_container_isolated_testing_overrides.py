from pyweb.core_container_context_override import *
def parent():
    c=Container();c.instance("value",1);return c
class Example:
    def __init__(self,x): self.x=x

def test_clone_container():
    assert clone_container(parent()).resolve("value")==1

def test_container_override_instances():
    assert container_override_instances(parent(),{"value":2}).resolve("value")==2

def test_container_override_factories():
    assert container_override_factories(parent(),{"value":lambda c:3}).resolve("value")==3

def test_container_without():
    assert not container_without(parent(),["value"]).bound("value")

def test_container_only():
    assert container_only(parent(),["value"]).keys()==("value",)

def test_container_catalog_diff():
    assert container_catalog_diff(parent(),Container())["removed"]==("value",)

def test_container_resolve_isolated():
    assert container_resolve_isolated(parent(),["value"],overrides={"value":2})=={"value":2}

def test_container_call_isolated():
    assert container_call_isolated(parent(),lambda x:x+1,arguments={"x":2})==3

def test_container_build_isolated():
    assert container_build_isolated(parent(),Example,arguments={"x":2}).x==2

def test_container_require_contract():
    assert container_require_contract(parent(),{"value":int})=={"value":1}
