from pyweb import billing_webhook_event_inventory as m
import pytest
p={'items':[{'id':'a','kind':'created','created':1},{'id':'b','kind':'updated','created':2}],'next_cursor':None}

def test_event_metadata_index():
    assert tuple(m.event_metadata_index(p))==('a','b')

def test_event_kind_names():
    assert m.event_kind_names(p)==('created','updated')

def test_event_select_kind():
    assert m.event_select_kind(p,'created')==(p['items'][0],)

def test_event_missing_ids():
    assert m.event_missing_ids(p,['a','c'])==('c',)

def test_event_require_ids():
    assert m.event_require_ids(p,['a'])==p

def test_event_kind_budget():
    assert m.event_kind_budget(p,{'created':1,'updated':1})=={'created':1,'updated':1}

def test_event_metadata_changes():
    assert m.event_metadata_changes(p,p)['changed']==()

def test_event_require_append_only():
    assert m.event_require_append_only(p,p)['added']==()

def test_event_inventory_digest():
    assert len(m.event_inventory_digest(p))==64

def test_event_inventory_audit():
    assert m.event_inventory_audit(p)['count']==2
