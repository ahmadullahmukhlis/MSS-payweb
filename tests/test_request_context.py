import pytest
from pyweb.request_context import *
@pytest.fixture(autouse=True)
def reset():
    with isolated():yield
def context_test(fn):
    with bind(x=1):
        with fn(x=2):assert get('x')==2
        return get('x')==1

def test_snapshot():
    assert snapshot()=={}

def test_get():
    assert get('x',3)==3

def test_contains():
    assert not contains('x')

def test_set_value():
    assert set_value('x',1) is None and get('x')==1

def test_remove():
    assert set_value('x',1) is None and remove('x') is None and not contains('x')

def test_clear():
    assert set_value('x',1) is None and clear() is None and snapshot()=={}

def test_bind():
    assert context_test(bind)

def test_isolated():
    assert context_test(isolated)

def test_new_request_id():
    assert len(new_request_id())==32

def test_request_id():
    assert request_id() is None

def test_ensure_request_id():
    assert ensure_request_id()==request_id()

def test_logging_fields():
    assert set_value('x',1) is None and logging_fields('x','y')=={'x':1}
