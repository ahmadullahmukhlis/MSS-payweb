import pytest
from datetime import date,timedelta
from pyweb.billing_invoice_aging_report import aging_report
NOW=date(2026,12,19)
def row(days=0,amount=100,id='a',currency='USD'): return dict(id=id,currency=currency,due=NOW-timedelta(days=days),outstanding_minor=amount)
def run(rows,**kw): return aging_report(rows,as_of=NOW,**kw)

def test_not_due():
    assert run([row(-1)])['USD']['current']==100

def test_due_today():
    assert run([row()])['USD']['current']==100

def test_first_bucket():
    assert run([row(30)])['USD']['1_30']==100

def test_second_bucket():
    assert run([row(31)])['USD']['31_60']==100

def test_third_bucket():
    assert run([row(90)])['USD']['61_90']==100

def test_oldest_bucket():
    assert run([row(91)])['USD']['90_plus']==100

def test_currency_separation():
    assert set(run([row(),row(id='b',currency='AFN')]))=={'USD','AFN'}

def test_zero_ignored():
    assert run([row(amount=0)])=={}

def test_duplicate_rejected():
    with pytest.raises(ValueError): run([row(),row()])

def test_inventory_bound():
    with pytest.raises(ValueError): run([row(),row(id='b')],maximum=1)
