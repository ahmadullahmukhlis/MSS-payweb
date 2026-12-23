import asyncio
import pytest
from pyweb.macro_registry import Macros

@pytest.fixture
def m():
    return Macros().register_many({"add":lambda v:v+1,"double":lambda v:v*2})

def test_require(m):
    assert m.require("add")["add"](1)==2

def test_names_under(m):
    assert m.names_under("a")==("add",)

def test_invoke_pipeline(m):
    assert m.invoke_pipeline(["add","double"],2)==6

def test_invoke_pipeline_async(m):
    assert asyncio.run(m.invoke_pipeline_async(["add","double"],2))==6

def test_invoke_many(m):
    assert m.invoke_many({"add":[1],"double":[3]})=={"add":2,"double":6}

def test_invoke_many_async(m):
    assert asyncio.run(m.invoke_many_async({"add":[2]}))=={"add":3}

def test_alias(m):
    assert m.alias("inc","add").call("inc",2)==3

def test_rename_many(m):
    assert m.rename_many({"add":"double","double":"add"}).call("add",3)==6

def test_restore(m):
    assert m.restore({"new":lambda:1}).names()==("new",)

def test_callable_report(m):
    assert m.callable_report()["add"]=={"async":False}
