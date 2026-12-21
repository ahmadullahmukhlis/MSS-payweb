from pyweb import database_column_default_contract as m
import pytest
rows={'id':None,'status':"'new'",'count':'0'}

def test_validate_default_inventory():
    assert m.validate_default_inventory(rows)==rows

def test_default_inventory_counts():
    assert m.default_inventory_counts(rows)=={'total':3,'defaulted':2,'defaultless':1}

def test_default_select():
    assert m.default_select(rows,['id'])=={'id':None}

def test_default_matching_columns():
    assert m.default_matching_columns(rows,'0')==('count',)

def test_default_inventory_compare():
    assert m.default_inventory_compare(rows,{'id':None})=={}

def test_default_inventory_ready():
    assert not m.default_inventory_ready(rows,{'id':None},exact=True)

def test_default_inventory_document():
    assert m.default_inventory_document({'id':None})==[{'column':'id','default':None}]

def test_default_inventory_from_document():
    assert m.default_inventory_from_document(m.default_inventory_document(rows))==rows

def test_default_require_inventory():
    assert m.default_require_inventory(rows,{'count':'0'})==rows

def test_default_change_summary():
    assert m.default_change_summary(rows,{'id':None,'count':'1'})=={'added':(),'removed':('status',),'changed':('count',)}

def test_denial():
    with pytest.raises(ValueError): m.default_require_inventory(rows,{'count':'1'})
