import pytest
from pyweb import distributed_rate_limit_route_contract as m
import asyncio
from fastapi import HTTPException
class Limiter:
    def __init__(self,allowed=True):self.allowed=allowed;self.keys=[]
    def allow(self,key):self.keys.append(key);return self.allowed

def test_validate_namespace():
    with pytest.raises(ValueError):m.validate_namespace("a:b")

def test_validate_identity():
    with pytest.raises(ValueError):m.validate_identity("a\n")

def test_scoped_key():
    assert m.scoped_key("a","u")!=m.scoped_key("b","u")

def test_rate_decision():
    l=Limiter(False);assert m.rate_decision(l,"a","u")=={"allowed":False,"namespace":"a"}

def test_require_allowed():
    with pytest.raises(HTTPException) as e:m.require_allowed(Limiter(False),"a","u")
    assert e.value.status_code==429

def test_strict_limit_dependency():
    assert asyncio.run(m.strict_limit_dependency(Limiter(),lambda r:"u",namespace="a")(None)) is True

def test_compose_identities():
    a=m.compose_identities(lambda r:"ab",lambda r:"c");b=m.compose_identities(lambda r:"a",lambda r:"bc");assert asyncio.run(a(None))!=asyncio.run(b(None))

def test_validate_policies():
    l=Limiter();f=lambda r:"u"
    with pytest.raises(ValueError):m.validate_policies([(l,f,"a"),(l,f,"a")])

def test_multi_limit_dependency():
    a=Limiter();b=Limiter(False);c=m.multi_limit_dependency([(a,lambda r:"u","a"),(b,lambda r:"u","b")])
    with pytest.raises(HTTPException):asyncio.run(c(None))
    assert len(a.keys)==len(b.keys)==1

def test_policy_names():
    assert m.policy_names([(Limiter(),lambda r:"u","a")])==("a",)
