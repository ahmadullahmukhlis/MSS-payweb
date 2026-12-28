import pytest
from types import SimpleNamespace as N
from pyweb import queue_handler_registry_audit as m

def test_registry_validation():
    for names in ({"a":1},None,["a\n"],[" "]):
        with pytest.raises(ValueError):m.handler_registry_digest(names)
    with pytest.raises(ValueError):m.registered_names(N(handlers={" ":None}))

def test_digest_validation():
    q=N(handlers={"a":None})
    with pytest.raises(ValueError):m.handler_registry_verify(q,"é"*64)
    assert m.handler_registry_verify(q,m.handler_registry_digest(["a"]))==("a",)

def test_manifest_rejects_duplicate_names():
    manifest={"handlers":["a","a"],"digest":m.handler_registry_digest(["a"])}
    with pytest.raises(ValueError):m.handler_manifest_validate(manifest)

def test_orphan_totals_include_all_pages(monkeypatch):
    def page(queue,*,limit,after,states):
        return {"items":{"a":2},"next_cursor":"a"} if after is None else {"items":{"b":3},"next_cursor":None}
    monkeypatch.setattr(m,"audit_page",page)
    assert m.orphan_job_count(None,limit=1)==5
    assert m.orphan_handler_names(None,limit=1)==("a","b")

def test_dependency_closure_rejects_cycle_and_missing():
    q=N(handlers={"a":None,"b":None})
    with pytest.raises(ValueError):m.handler_dependency_closure(q,{"a":["b"],"b":["a"]},"a")
    with pytest.raises(ValueError):m.handler_dependency_closure(q,{"a":["unknown"]},"a")
    assert m.handler_dependency_closure(q,{"a":["b"]},"a")==("b",)
