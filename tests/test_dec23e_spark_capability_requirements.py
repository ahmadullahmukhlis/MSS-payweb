import asyncio
import pytest
from pyweb.spark_entitlements import *

@pytest.fixture
def plans():
    class Stub(SaaSPlans):
        def __init__(self):
            self.plans={"price_basic":frozenset({"read"}),"price_pro":frozenset({"read","export"})}
        def capabilities(self,principal,customer,subscription):
            if principal is None: raise PermissionError("Denied")
            return frozenset({"read"})
    return Stub()

def test_selection():
    assert capability_selection(["read"])==("read",)

def test_catalog(plans):
    assert capability_catalog(plans)=={"read","export"}

def test_decision(plans):
    assert capability_decision(plans,"u","c","s",["read","export"],mode="any")["allowed"]
    assert not capability_decision(plans,"u","c","s",["read","export"])["allowed"]

def test_require(plans):
    with pytest.raises(PermissionError): require_capabilities(plans,"u","c","s",["export"])

def test_projection(plans):
    assert capability_projection(plans,"u","c","s",["read","export"])=={"read":True,"export":False}

def test_operation(plans):
    assert capability_authorized_operation(plans,"u","c","s",["read"],lambda d:d["allowed"])

def test_async(plans):
    async def operation(decision): return decision["allowed"]
    assert asyncio.run(capability_authorized_async(plans,"u","c","s",["read"],operation))

def test_candidates(plans):
    assert capability_plan_candidates(plans,["export"])==("price_pro",)

def test_difference(plans):
    assert capability_plan_difference(plans,"price_basic","price_pro")["added"]==("export",)

def test_guard(plans):
    guard=capability_dependency(plans,lambda:None,["read"])
    assert guard({"principal":"u","customer":"c","subscription":"s"})["allowed"]
    with pytest.raises(Exception) as err: guard(None)
    assert err.value.status_code==401
