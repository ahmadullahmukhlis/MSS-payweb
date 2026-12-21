from pyweb.collection_keyed_change_set import keyed_changes
from pyweb.collection_keyed_change_set import change_set_counts, change_set_dirty, change_set_affected, change_set_field_counts, change_set_require_no_deletes, change_set_require_budget, change_set_report, change_set_authorize, change_set_update_fields, change_set_select

def test_change_set_counts():
    before=[{'id':1,'name':'a'}];after=[{'id':1,'name':'b'},{'id':2,'name':'c'}];ch=keyed_changes(before,after,identity='id',fields=['name'])
    assert change_set_counts(ch)['updated']==1


def test_change_set_dirty():
    before=[{'id':1,'name':'a'}];after=[{'id':1,'name':'b'},{'id':2,'name':'c'}];ch=keyed_changes(before,after,identity='id',fields=['name'])
    assert change_set_dirty(ch)


def test_change_set_affected():
    before=[{'id':1,'name':'a'}];after=[{'id':1,'name':'b'},{'id':2,'name':'c'}];ch=keyed_changes(before,after,identity='id',fields=['name'])
    assert change_set_affected(ch)==(2,1)


def test_change_set_field_counts():
    before=[{'id':1,'name':'a'}];after=[{'id':1,'name':'b'},{'id':2,'name':'c'}];ch=keyed_changes(before,after,identity='id',fields=['name'])
    assert change_set_field_counts(ch)=={'name':1}


def test_change_set_require_no_deletes():
    before=[{'id':1,'name':'a'}];after=[{'id':1,'name':'b'},{'id':2,'name':'c'}];ch=keyed_changes(before,after,identity='id',fields=['name'])
    assert change_set_require_no_deletes(ch) is ch


def test_change_set_require_budget():
    before=[{'id':1,'name':'a'}];after=[{'id':1,'name':'b'},{'id':2,'name':'c'}];ch=keyed_changes(before,after,identity='id',fields=['name'])
    assert change_set_require_budget(ch,2) is ch


def test_change_set_report():
    before=[{'id':1,'name':'a'}];after=[{'id':1,'name':'b'},{'id':2,'name':'c'}];ch=keyed_changes(before,after,identity='id',fields=['name'])
    assert change_set_report(before,after,identity='id',fields=['name'])['dirty']


def test_change_set_authorize():
    before=[{'id':1,'name':'a'}];after=[{'id':1,'name':'b'},{'id':2,'name':'c'}];ch=keyed_changes(before,after,identity='id',fields=['name'])
    assert change_set_authorize(ch,1,lambda *a:True) is ch


def test_change_set_update_fields():
    before=[{'id':1,'name':'a'}];after=[{'id':1,'name':'b'},{'id':2,'name':'c'}];ch=keyed_changes(before,after,identity='id',fields=['name'])
    assert change_set_update_fields(ch,1)==('name',)


def test_change_set_select():
    before=[{'id':1,'name':'a'}];after=[{'id':1,'name':'b'},{'id':2,'name':'c'}];ch=keyed_changes(before,after,identity='id',fields=['name'])
    assert change_set_select(ch,[1])['created']==[]
