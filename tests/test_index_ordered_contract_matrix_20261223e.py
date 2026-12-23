import pytest
from pyweb import database_index_column_order_audit as m
@pytest.fixture
def rows():return [{'name':'ix_ab','columns':('a','b'),'unique':True},{'name':'ix_c','columns':('c',),'unique':False}]

def test_index_contract(rows):
    assert m.index_contract(['a','b'],unique=True)['columns']==('a','b')

def test_index_contracts(rows):
    with pytest.raises(ValueError):m.index_contracts([{'columns':['a'],'unique':True,'match':'prefix'}])

def test_matching_index_names(rows):
    assert m.matching_index_names(rows,{'columns':['a'],'match':'prefix'})==('ix_ab',)

def test_index_contract_report(rows):
    assert not m.index_contract_report(rows,[{'columns':['b','a']}])[0]['matches']

def test_index_contract_failures(rows):
    assert m.index_contract_failures(rows,[{'columns':['a','b'],'unique':False}])

def test_require_index_contracts(rows):
    with pytest.raises(RuntimeError):m.require_index_contracts(rows,[{'columns':['missing']}])

def test_index_duplicate_signatures(rows):
    assert m.index_duplicate_signatures(rows+[{'name':'copy','columns':('c',),'unique':False}])==(('copy','ix_c'),)

def test_index_table_contract_report(rows):
    assert callable(m.index_table_contract_report)

def test_index_schema_contract_report(rows):
    with pytest.raises(ValueError):m.index_schema_contract_report(None,[])

def test_require_index_schema_contracts(rows):
    assert m.require_index_schema_contracts(None,{})=={}
