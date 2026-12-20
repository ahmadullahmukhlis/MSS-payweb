import pytest
import asyncio
from types import SimpleNamespace
from fastapi import HTTPException
from pyweb.http_method_policy_dependency import require_methods
def run(method,*allowed,**kw):return asyncio.run(require_methods(*allowed,**kw)(SimpleNamespace(method=method)))
def denied(method,*allowed,**kw):
    with pytest.raises(HTTPException) as e:run(method,*allowed,**kw)
    assert e.value.status_code==405
    return e.value.headers['Allow']

def test_allowed():
    assert run('GET','GET')=='GET'

def test_denied():
    assert denied('POST','GET')=='GET'

def test_sorted_allow():
    assert denied('POST','GET','DELETE','GET')=='DELETE, GET'

def test_head_opt_in():
    assert run('HEAD','GET',head_with_get=True)=='HEAD'

def test_head_default():
    assert denied('HEAD','GET')=='GET'

def test_head_without_get():
    assert denied('HEAD','POST',head_with_get=True)=='POST'

def test_explicit_head():
    assert run('HEAD','HEAD')=='HEAD'

def test_invalid_method():
    with pytest.raises(ValueError):require_methods([])

def test_empty():
    with pytest.raises(ValueError):require_methods()

def test_invalid_flag():
    with pytest.raises(ValueError):require_methods('GET',head_with_get=1)
