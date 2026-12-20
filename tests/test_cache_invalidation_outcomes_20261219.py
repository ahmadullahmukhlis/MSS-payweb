import pytest
from pyweb import cache_transactional_invalidation as m
from unittest.mock import Mock,patch
from types import SimpleNamespace
def session():
    root=object()
    return SimpleNamespace(in_transaction=lambda:True,in_nested_transaction=lambda:False,get_transaction=lambda:root)

def test_validate_invalidation_keys():
    with pytest.raises(ValueError):m.validate_invalidation_keys("key")

def test_invalidation_request():
    assert m.invalidation_request(session(),Mock(),["a","a"])[1]==("a",)

def test_invalidate_keys():
    c=Mock();c.forget.side_effect=[OSError(),None];assert m.invalidate_keys(c,["a","b"])=={"completed":("b",),"failures":{"a":"OSError"}}

def test_retry_invalidation():
    assert m.retry_invalidation(Mock(),{"failures":{}})=={"completed":(),"failures":{}}

def test_invalidation_summary():
    assert m.invalidation_summary({"completed":["a"],"failures":{}})["successful"]

def test_require_invalidation_success():
    with pytest.raises(RuntimeError):m.require_invalidation_success({"failures":{"a":"OSError"}})

def test_register_one_shot():
    s=session();c=Mock()
    with patch.object(m.event,"listen"):
        state,(commit,end)=m.register_one_shot(s,c,["a"])
        commit(s);end(s,s.get_transaction());end(s,s.get_transaction())
        assert state["status"]=="completed";c.forget.assert_called_once_with("a")

def test_detach_registration():
    s=session()
    with patch.object(m.event,"listen"):
        reg=m.register_one_shot(s,Mock(),["a"])
        with pytest.raises(RuntimeError):m.detach_registration(s,reg)

def test_registration_report():
    assert m.registration_report(({"status":"pending","result":None},()))["outcome"] is None

def test_require_committed_invalidation():
    with pytest.raises(RuntimeError):m.require_committed_invalidation(({"status":"rolled_back","result":None},()))
