import pytest
from pyweb.cache_transactional_invalidation import (
    invalidation_result_validate, invalidation_result_document, invalidation_result_load,
    invalidation_result_keys, invalidation_reconcile, invalidation_retry_round,
    invalidation_retry_limit, invalidation_authorized, invalidation_combine,
    invalidation_pending_report,
)
class Cache:
    def __init__(self):
        self.calls=[]
    def forget(self,key):
        self.calls.append(key)

def result():
    return {"completed": ("a",), "failures":{"b":"RuntimeError"}}

def test_validate():
    with pytest.raises(ValueError):
        invalidation_result_validate({"completed":["a","a"],"failures":{}})

def test_document():
    assert invalidation_result_document(result())["completed"] == ["a"]

def test_load():
    assert invalidation_result_load(invalidation_result_document(result())) == result()

def test_keys():
    assert invalidation_result_keys(result()) == ("a","b")

def test_reconcile():
    assert invalidation_reconcile(result(), {"completed":("b",),"failures":{}})["failures"] == {}

def test_retry():
    cache = Cache()
    assert invalidation_retry_round(cache,result())["completed"] == ("a","b")
    assert cache.calls == ["b"]

def test_retry_limit():
    assert invalidation_retry_limit(Cache(),result(),attempts=0) == result()

def test_authorized():
    cache = Cache()
    with pytest.raises(PermissionError):
        invalidation_authorized(cache, ["a"], actor=1, authorize=lambda *_: False)
    assert not cache.calls

def test_combine():
    with pytest.raises(ValueError):
        invalidation_combine([result(),result()])

def test_report():
    assert invalidation_pending_report(result())["pending_keys"] == ("b",)
