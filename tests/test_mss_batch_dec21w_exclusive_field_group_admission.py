from pyweb import validation_mutually_exclusive_fields as m
import pytest
data={'email':'a@example.com','phone':None,'name':'A'}
fields=['email','phone']

def test_group_population_count():
    assert m.group_population_count(data,fields)==1

def test_group_is_empty():
    assert not m.group_is_empty(data,fields)

def test_group_is_full():
    assert not m.group_is_full(data,fields)

def test_group_population_report():
    assert m.group_population_report(data,fields)['missing']==('phone',)

def test_group_require_cardinality():
    assert m.group_require_cardinality(data,fields,minimum=1,maximum=1)=={'email':'a@example.com'}

def test_group_require_all_or_none():
    assert m.group_require_all_or_none({},fields)=={}

def test_group_inventory():
    assert m.group_inventory({'contact':fields})=={'contact':tuple(fields)}

def test_group_overlap():
    assert m.group_overlap({'a':['email'],'b':fields})=={'email':('a','b')}

def test_group_require_disjoint():
    assert m.group_require_disjoint({'a':fields})=={'a':tuple(fields)}

def test_group_batch_report():
    assert m.group_batch_report(data,{'contact':fields})['contact']['count']==1
