import asyncio,pytest
from contextlib import nullcontext
from pyweb.container_managed_resources import *
class C:
    def bound(self,k):return k=="a"
    def scope(self):return nullcontext()
    def resolve(self,k):return nullcontext(1)
c=C();p={"a":int}
def test_contract():assert resource_value_contract(c,p)==p
def test_values():
    with pytest.raises(TypeError):resource_check_values({"a":"1"},p)
def test_scope():
    with resource_checked_scope(c,p) as values:assert values=={"a":1}
def test_async_scope():
    async def go():
        async with async_resource_checked_scope(c,p) as v:return v
    assert asyncio.run(go())=={"a":1}
def test_call():assert resource_checked_call(c,p,lambda v:v["a"])==1
def test_async_call():assert asyncio.run(async_resource_checked_call(c,p,lambda v:v["a"]))==1
def test_auth():
    with pytest.raises(PermissionError):resource_authorized_contract(c,p,actor=None,authorize=lambda *_:True)
def test_dependency():
    it=resource_checked_dependency(c,p)();assert next(it)=={"a":1};it.close()
def test_async_dep():
    async def go():
        it=async_resource_checked_dependency(c,p)();v=await anext(it);await it.aclose();return v
    assert asyncio.run(go())=={"a":1}
def test_health():assert resource_health_checks(c,p,{"a":lambda v:v==1})=={"a":True}
