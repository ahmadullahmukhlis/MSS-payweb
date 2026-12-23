import pytest
from pyweb.exception_handlers import ExceptionHandlers
from pyweb.structured_errors import Problem
@pytest.fixture
def h(): return ExceptionHandlers().register_problem(ValueError,Problem(400,"Bad request"))

def test_count(h):
    assert h.count()==1

def test_handler_for(h):
    assert callable(h.handler_for(ValueError))

def test_replace(h):
    assert h.replace(ValueError,lambda r,e:Problem(422,'Invalid')).count()==1

def test_register_many(h):
    assert h.register_many({KeyError:lambda r,e:Problem(404,'Missing')}).count()==2

def test_missing_kinds(h):
    assert h.missing_kinds([ValueError,KeyError])==(KeyError,)

def test_clone(h):
    assert h.clone().handler_for(ValueError) is h.handler_for(ValueError)

def test_select(h):
    assert h.select([ValueError]).kinds()==(ValueError,)

def test_merge(h):
    assert h.merge(ExceptionHandlers()).count()==1

def test_matched_kind(h):
    assert h.matched_kind(UnicodeError()) is ValueError

def test_catalog(h):
    assert h.catalog()==({'exception':'builtins.ValueError','async':False},)
