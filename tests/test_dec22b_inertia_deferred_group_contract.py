import asyncio,pytest
from pyweb.inertia_deferred_group_contract import *
async def loader():return 1
G={"default":{"a":loader,"b":lambda:2}}
P=deferred_policy(G,{"a":lambda _:True,"b":lambda _:False})
def test_call():assert asyncio.run(async_deferred_call(loader))==1
def test_allowed():assert not asyncio.run(async_deferred_allowed(P,"user","b"))
def test_selection():
    with pytest.raises(PermissionError):asyncio.run(async_deferred_selection(P,"user",["b"]))
def test_limits():
    with pytest.raises(ValueError):async_deferred_limits(0,10)
def test_encode():
    with pytest.raises(ValueError):async_deferred_encode("abc",1)
def test_resolve():assert asyncio.run(async_deferred_resolve(G,["a","b"]))=={"a":1,"b":2}
def test_authorized():assert asyncio.run(async_deferred_authorized_resolve(P,"user",["a"]))=={"a":1}
def test_group():assert asyncio.run(async_deferred_group_resolve(G,"default"))["b"]==2
def test_auth_report():assert asyncio.run(async_deferred_authorization_report(P,"user"))["denied"]==("b",)
def test_report():assert asyncio.run(async_deferred_resolve_report(G,["a"]))["values"]=={"a":1}
