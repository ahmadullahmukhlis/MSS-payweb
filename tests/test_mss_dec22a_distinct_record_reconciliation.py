from pyweb import validation_distinct_records as m
import pytest
a=[{'id':1,'v':'a'},{'id':2,'v':'b'}]
b=[{'id':2,'v':'new'},{'id':3,'v':'c'}]

def test_record_key_index():
    assert len(m.record_key_index(a,['id']))==2

def test_record_key_merge():
    assert m.record_key_merge(a,b,['id'],conflict='last')[1]['v']=='new'

def test_record_key_join():
    assert m.record_key_join(a,b,['id'])[0][1]['v']=='new'

def test_record_key_left_only():
    assert m.record_key_left_only(a,b,['id'])==({'id':1,'v':'a'},)

def test_record_key_right_only():
    assert m.record_key_right_only(a,b,['id'])==({'id':3,'v':'c'},)

def test_record_key_changed_rows():
    assert m.record_key_changed_rows(a,b,['id'])[0]['after']['v']=='new'

def test_record_key_require_unchanged():
    assert m.record_key_require_unchanged(a,a,['id'])

def test_record_key_require_subset():
    assert m.record_key_require_subset(a[:1],a,['id'])==tuple(a[:1])

def test_record_key_reconciliation():
    assert m.record_key_reconciliation(a,b,['id'])=={'added':1,'removed':1,'changed':1,'unchanged':0}

def test_record_key_require_append_only():
    assert m.record_key_require_append_only(a,a+b[1:],['id'])==tuple(b[1:])

def test_duplicate_denied():
    with pytest.raises(ValueError): m.record_key_merge(a,b,['id'])
