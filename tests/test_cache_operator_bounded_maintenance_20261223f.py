import pytest
from unittest.mock import Mock
from pyweb import cli_cache_management as m

def test_cache_namespace_selection():
    assert m.cache_namespace_selection(['a','b'])==('a','b')

def test_cache_namespace_reports():
    with pytest.raises(ValueError):m.cache_namespace_reports(None,[])

def test_cache_expiry_buckets():
    with pytest.raises(ValueError):m.cache_expiry_buckets(None,thresholds=[10,5])

def test_cache_prune_budget():
    assert m.cache_prune_budget(limit=20)['limit']==20

def test_cache_prune_bounded():
    c=Mock(namespace='a');c.prune_namespace.side_effect=[{'removed':2,'more':True},{'removed':1,'more':False}];assert m.cache_prune_bounded(c)['removed']==3

def test_cache_prune_namespaces():
    with pytest.raises(ValueError):m.cache_prune_namespaces(None,['a'],max_batches=0)

def test_cache_key_metadata():
    c=Mock();c._selection.return_value={};assert m.cache_key_metadata(c,[])=={}

def test_cache_require_active():
    c=Mock();c._selection.return_value={};assert m.cache_require_active(c,[])=={}

def test_cache_report_summary():
    assert m.cache_report_summary({'a':{'active':1,'expired':2,'total':3}})['total']==3

def test_cache_expired_ratio():
    assert m.cache_expired_ratio({'active':3,'expired':1,'total':4})==.25
