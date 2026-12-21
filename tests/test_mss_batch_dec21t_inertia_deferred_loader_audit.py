from pyweb import inertia_deferred_group_contract as m
import pytest
def a(): return 1
def b(): return 2
rows={'main':{'alpha':a},'secondary':{'beta':b}}

def test_deferred_group_count():
    assert m.deferred_group_count(rows)==2

def test_deferred_prop_count():
    assert m.deferred_prop_count(rows)==2

def test_deferred_group_for():
    assert m.deferred_group_for(rows,'beta')=='secondary'

def test_deferred_missing_props():
    assert m.deferred_missing_props(rows,['alpha','missing'])==('missing',)

def test_deferred_loader():
    assert m.deferred_loader(rows,'alpha') is a

def test_deferred_replace_loader():
    assert m.deferred_loader(m.deferred_replace_loader(rows,'alpha',b),'alpha') is b

def test_deferred_group_sizes():
    assert m.deferred_group_sizes(rows)=={'main':1,'secondary':1}

def test_deferred_require_group_size():
    assert m.deferred_require_group_size(rows,1)==rows

def test_deferred_loader_changes():
    assert m.deferred_loader_changes(rows,m.deferred_replace_loader(rows,'alpha',b))['replaced']==('alpha',)

def test_deferred_resolve_report():
    assert m.deferred_resolve_report(rows,['alpha'])['values']=={'alpha':1}
