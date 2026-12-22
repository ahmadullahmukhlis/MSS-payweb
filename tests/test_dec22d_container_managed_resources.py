import asyncio,pytest
from contextlib import contextmanager,nullcontext
from pyweb.container_managed_resources import *
G={"b":["a"],"a":[]}
class Container:
    def __init__(self):self.log=[]
    def bound(self,k):return k in G
    def scope(self):return nullcontext()
    @contextmanager
    def resolve(self,k):
        self.log.append("+"+k)
        try:yield k
        finally:self.log.append("-"+k)
def test_graph():assert resource_dependency_graph(G)["b"]==("a",)
def test_order():assert resource_dependency_order(G)==("a","b")
def test_selection():assert resource_dependency_selection(G,["b"])=={"a":(),"b":("a",)}
def test_require():assert resource_dependency_require(Container(),G)==("a","b")
def test_scope():
    c=Container()
    with resource_ordered_scope(c,G):pass
    assert c.log==["+a","+b","-b","-a"]
def test_async_scope():
    async def run():
        async with resource_ordered_async_scope(Container(),G) as v:return v
    assert asyncio.run(run())=={"a":"a","b":"b"}
def test_call():assert resource_ordered_call(Container(),G,lambda v:v["b"])=="b"
def test_async_call():assert asyncio.run(resource_ordered_async_call(Container(),G,lambda v:v["a"]))=="a"
def test_dependency():
    d=resource_ordered_dependency(Container(),G)();assert next(d)["b"]=="b";d.close()
def test_report():assert resource_dependency_report(Container(),G)["edges"]==1
