from pyweb import validation_distinct_records as m
import pytest
rows=[{'id':1,'name':'A'},{'id':2,'name':'a'},{'id':1,'name':'B'}]

def test_record_keys():
    assert len(m.record_keys(rows,['id']))==3

def test_composite_duplicate_indices():
    assert m.composite_duplicate_indices(rows,['id'])==(2,)

def test_distinct_record_indices():
    assert m.distinct_record_indices(rows,['id'])==(0,1)

def test_record_duplicate_groups():
    assert m.record_duplicate_groups(rows,['name'],casefold=True)==((0,1),)

def test_distinct_count():
    assert m.distinct_count(rows,['id'])==2

def test_require_distinct_records():
    assert m.require_distinct_records(rows,['id','name'])

def test_record_distinct_report():
    assert m.record_distinct_report(rows,['id'])=={'count':3,'distinct':2,'duplicates':(2,)}

def test_record_key_overlap():
    assert m.record_key_overlap(rows[:1],rows[2:],['id'])==1

def test_record_disjoint():
    assert m.record_disjoint(rows[:1],rows[1:2],['id'])

def test_record_key_changes():
    assert m.record_key_changes(rows[:1],rows[1:],['id'])=={'added':1,'removed':0,'retained':1}
