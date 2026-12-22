from pyweb import reactive_field_permission_adapter as m
from types import SimpleNamespace
import pytest
data=SimpleNamespace(model_fields_set={'name'})

def test_field_inventory():
    assert m.field_inventory(data)==('name',)

def test_field_permission_report():
    assert m.field_permission_report('u',data,lambda *a:True)['allowed']==('name',)

def test_field_require_permissions():
    assert m.field_require_permissions('u',data,lambda *a:True)==('name',)

def test_field_allowlist_policy():
    assert m.field_allowlist_policy(['name'])=={'name'}

def test_field_require_allowlist():
    assert m.field_require_allowlist(data,['name'])==('name',)

def test_field_checked_handler():
    assert m.field_checked_handler(lambda u,d:1,lambda *a:True,fields=['name'])('u',data)==1

def test_field_permission_matrix():
    assert m.field_permission_matrix('u',['name','id'],lambda u,f:f=='name')=={'id':False,'name':True}

def test_field_require_nonempty():
    assert m.field_require_nonempty(data)==('name',)

def test_field_require_dependencies():
    assert m.field_require_dependencies(data,{'name':[]})==('name',)

def test_field_guarded_update():
    assert m.field_guarded_update(lambda u,d:'ok',lambda *a:True,fields=['name'],dependencies={})('u',data)=='ok'
