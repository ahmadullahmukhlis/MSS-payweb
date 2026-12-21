from pyweb import collection_keyed_change_set as m
import pytest

c=m.keyed_changes([{'id':1,'v':1},{'id':2,'v':2},{'id':4,'v':4}],[{'id':1,'v':2},{'id':3,'v':3},{'id':4,'v':4}],identity='id',fields=['v'])

def test_change_set_created_ids():
    assert m.change_set_created_ids(c)==(3,)

def test_change_set_updated_ids():
    assert m.change_set_updated_ids(c)==(1,)

def test_change_set_deleted_ids():
    assert m.change_set_deleted_ids(c)==(2,)

def test_change_set_unchanged_ids():
    assert m.change_set_unchanged_ids(c)==(4,)

def test_change_set_require_no_creates():
    assert m.change_set_require_no_creates(m.change_set_select(c,[1]))['created']==[]

def test_change_set_require_no_updates():
    assert m.change_set_require_no_updates(m.change_set_select(c,[3]))['updated']==[]

def test_change_set_require_actions():
    assert m.change_set_require_actions(c,['created','updated','deleted']) is c

def test_change_set_require_fields():
    assert m.change_set_require_fields(c,['v']) is c

def test_change_set_require_action_budgets():
    assert m.change_set_require_action_budgets(c,created=1,updated=1,deleted=1) is c

def test_change_set_action_for():
    assert m.change_set_action_for(c,1)=='updated' and m.change_set_action_for(c,5) is None

def test_admission_rejects():
    with pytest.raises(ValueError): m.change_set_require_no_creates(c)
    with pytest.raises(ValueError): m.change_set_require_fields(c,[])
    with pytest.raises(ValueError): m.change_set_require_action_budgets(c,deleted=0)
