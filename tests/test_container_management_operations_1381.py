from pyweb.container import Container
import pytest

def test_singleton():
    c=Container();c.singleton("x",lambda _:object())
    assert c.resolve("x") is c.resolve("x")

def test_scoped():
    c=Container();c.scoped("x",lambda _:object())
    with c.scope():first=c.resolve("x");assert c.resolve("x") is first
    with c.scope():assert c.resolve("x") is not first

def test_alias():
    c=Container();c.instance("target",1);c.alias("alias","target")
    assert c.resolve("alias")==1
    with pytest.raises(ValueError):c.alias("target","alias")

def test_bound_all():
    c=Container();c.instance("a",1)
    assert c.bound_all(["a"])
    assert not c.bound_all(["a","b"])

def test_resolved_keys():
    c=Container();c.singleton("a",lambda _:1);c.instance("b",2)
    assert c.resolved_keys()==("b",)
    c.resolve("a")
    assert c.resolved_keys()==("a","b")
