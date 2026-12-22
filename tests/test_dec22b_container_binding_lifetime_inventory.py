import pytest
from graphlib import CycleError
from pyweb.container_binding_lifetime_inventory import *
class Fake:
    def keys(self):return ("a","b","c")
    def bound(self,k):return k in self.keys()
    def lifetime(self,k):return {"a":"singleton","b":"transient","c":"scoped"}[k]
    def resolved(self,k):return False
    def resolve(self,k):return k
C=Fake();G={"a":["b"]}
def test_graph():assert binding_dependency_graph(C,G)=={"a":("b",)}
def test_order():assert binding_startup_order(C,G)==("b","a")
def test_dependents():assert binding_dependents(C,G,"b")==("a",)
def test_closure():assert binding_dependency_closure(C,G,"a")==("b",)
def test_scope():assert binding_scope_violations(C,{"a":["b"],"b":["c"]})==(("a","c"),)
def test_cycle():
    with pytest.raises(CycleError):binding_validate_graph(C,{"a":["b"],"b":["a"]})
def test_resolve():assert binding_startup_resolve(C,G)=={"b":"b","a":"a"}
def test_report():assert binding_dependency_report(C,G)["order"]==("b","a")
def test_checks():assert binding_startup_checks(C,G,{"a":lambda v:v=="a"})=={"a":True}
def test_require():
    with pytest.raises(RuntimeError):binding_require_startup(C,G,{"a":lambda _:False})
