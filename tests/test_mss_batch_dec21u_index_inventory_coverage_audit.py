from pyweb import database_index_inventory as m
import pytest
rows=[{'name':'ix_a','columns':['a'],'unique':False},{'name':'ix_ab','columns':['a','b'],'unique':True}]

def test_validate_index_rows():
    assert m.validate_index_rows(rows)==tuple(rows)

def test_index_by_name():
    assert m.index_by_name(rows,'ix_a')==rows[0]

def test_index_column_coverage():
    assert m.index_column_coverage(rows)==('a','b')

def test_index_composite_names():
    assert m.index_composite_names(rows)==('ix_ab',)

def test_index_unique_names():
    assert m.index_unique_names(rows)==('ix_ab',)

def test_index_inventory_digest():
    assert m.index_inventory_digest(rows)==m.index_inventory_digest(rows[::-1])

def test_index_inventory_diff():
    assert m.index_inventory_diff(rows,rows[:1])['removed']==('ix_ab',)

def test_index_require_unique():
    assert m.index_require_unique(rows,['a','b'])==('ix_ab',)

def test_index_prefix_coverage():
    assert m.index_prefix_coverage(rows,{'a':['a']})=={'a':('ix_a','ix_ab')}

def test_index_require_prefixes():
    assert m.index_require_prefixes(rows,{'b':['a','b']})=={'b':('ix_ab',)}
