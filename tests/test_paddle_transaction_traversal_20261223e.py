import pytest
from unittest.mock import Mock
from pyweb import paddle_transactions as m
@pytest.fixture
def row():return {'id':'txn_'+'a'*26,'status':'completed','currency':'USD','total_minor':'1234'}

def test_transaction_minor(row):
    assert m.transaction_minor('1234')==1234

def test_validate_transaction_summary(row):
    assert m.validate_transaction_summary(row)==row

def test_transaction_page_contract(row):
    assert m.transaction_page_contract({'data':[row],'next_after':None})['data']==[row]

def test_transaction_pages(row):
    with pytest.raises(ValueError):list(m.transaction_pages(None,None,'x',max_pages=0))

def test_transaction_collect(row):
    assert m.transaction_collect([{'data':[row],'next_after':None}])['complete']

def test_transaction_currency_totals(row):
    assert m.transaction_currency_totals([row])=={'USD':1234}

def test_transaction_status_counts(row):
    assert m.transaction_status_counts([row])=={'completed':1}

def test_transaction_select_status(row):
    assert m.transaction_select_status([row],['completed'])==(row,)

def test_transaction_history_report(row):
    assert m.transaction_history_report({'data':[row],'complete':True})['count']==1

def test_inspect_transaction_history(row):
    with pytest.raises(ValueError):m.inspect_transaction_history(None,None,'x',max_pages=0)
