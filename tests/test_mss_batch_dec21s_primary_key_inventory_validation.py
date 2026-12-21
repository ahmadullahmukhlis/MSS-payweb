from pyweb import database_schema_primary_key_contract as m
import pytest
rows={'a':('id',),'b':('a','b'),'c':(),'d':None}

def test_validate_primary_key_inventory():
    assert m.validate_primary_key_inventory(rows)==rows

def test_primary_key_widths():
    assert m.primary_key_widths(rows)=={'a':1,'b':2,'c':0,'d':None}

def test_primary_key_counts():
    assert m.primary_key_counts(rows)=={'single':1,'composite':1,'keyless':1,'missing':1}

def test_tables_with_key_column():
    assert m.tables_with_key_column(rows,'id')==('a',)

def test_require_keyed_inventory():
    assert m.require_keyed_inventory({'a':['id']})=={'a':('id',)}

def test_require_single_key_inventory():
    assert m.require_single_key_inventory({'a':['id']})=={'a':('id',)}

def test_primary_key_inventory_document():
    assert m.primary_key_inventory_document({'a':('id',)})==[{'table':'a','columns':['id']}]

def test_primary_key_inventory_from_document():
    assert m.primary_key_inventory_from_document(m.primary_key_inventory_document(rows))==rows

def test_primary_key_contract_report():
    assert m.primary_key_contract_report(rows,{'b':['b','a']},ordered=False)=={}

def test_primary_key_contract_ready():
    assert not m.primary_key_contract_ready(rows,{'c':['id']})

def test_reject_keyless():
    with pytest.raises(ValueError): m.require_keyed_inventory(rows)
