import pytest
from pyweb import cache_stampede_control as m
from unittest.mock import Mock
def loader():
    l=Mock();l.get.side_effect=lambda k,f,**kw:f();return l

def test_validate_key():
    with pytest.raises(ValueError):m.validate_key("")

def test_validate_options():
    with pytest.raises(ValueError):m.validate_options(60,30,float("nan"))

def test_load_checked():
    assert m.load_checked(loader(),"a",lambda:1)==1

def test_load_authorized():
    with pytest.raises(PermissionError):m.load_authorized(loader(),"a",lambda:1,actor=None,authorize=lambda *a:True)

def test_prepare_loads():
    with pytest.raises(ValueError):m.prepare_loads([("a",lambda:1),("a",lambda:2)])

def test_warm_many():
    assert m.warm_many(loader(),[("a",lambda:1)])=={"a":1}

def test_warm_authorized():
    with pytest.raises(PermissionError):m.warm_authorized(loader(),[("a",lambda:1)],actor=1,authorize=lambda *a:False)

def test_warm_report():
    assert m.warm_report(loader(),[("a",lambda:1)])["completed"]==("a",)

def test_require_warmed():
    with pytest.raises(RuntimeError):m.require_warmed({"timeouts":["a"]})

def test_loader_scope():
    l=loader();assert m.loader_scope(l,"other").namespace=="other"
