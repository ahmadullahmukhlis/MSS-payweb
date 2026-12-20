import pytest
from pyweb import database_cache_namespace_pruning as m
from types import SimpleNamespace
from contextlib import nullcontext
def cache(keys):
    return SimpleNamespace(namespace="demo",db=SimpleNamespace(transaction=lambda:nullcontext(SimpleNamespace(scalars=lambda q:iter(keys),execute=lambda q:SimpleNamespace(rowcount=len(keys))))))
def allow(*a):return True

def test_validate_cutoff():
    with pytest.raises(ValueError):m.validate_cutoff(1,True)

def test_namespace_prefix():
    assert m.namespace_prefix(cache([]))=="demo:"

def test_validate_keys():
    with pytest.raises(ValueError):m.validate_keys(cache([]),["other:a"])

def test_preview_expired():
    assert m.preview_expired(cache(["demo:a"]),before=1,actor=1,authorize=allow)["keys"]==("demo:a",)

def test_validate_preview():
    with pytest.raises(ValueError):m.validate_preview(cache([]),{"namespace":"other","before":1,"keys":[]})

def test_preview_report():
    assert m.preview_report(cache([]),{"namespace":"demo","before":1,"keys":[]})["selected"]==0

def test_execute_preview():
    assert m.execute_preview(cache(["demo:a"]),{"namespace":"demo","before":1,"keys":["demo:a"]},actor=1,authorize=allow,confirmed=True)["deleted"]==1

def test_prune_result():
    assert m.prune_result({"selected":2,"deleted":1})["skipped"]==1

def test_require_complete():
    with pytest.raises(RuntimeError):m.require_complete({"selected":1,"deleted":0})

def test_execute_report():
    assert m.execute_report(cache([]),{"namespace":"demo","before":1,"keys":[]},actor=1,authorize=allow,confirmed=True)["skipped"]==0
