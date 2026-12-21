from pyweb import billing_invoice_aging_report as m
from datetime import date
import pytest
today=date(2026,3,1)
rows=[{'id':'a','currency':'AFN','due':date(2026,2,1),'outstanding_minor':100},{'id':'b','currency':'USD','due':today,'outstanding_minor':20}]

def test_aging_bucket():
    assert m.aging_bucket(rows[0]['due'],today)=='1_30'

def test_aging_totals():
    assert m.aging_totals(rows,as_of=today)=={'AFN':100,'USD':20}

def test_aging_overdue_totals():
    assert m.aging_overdue_totals(rows,as_of=today)=={'AFN':100,'USD':0}

def test_aging_current_totals():
    assert m.aging_current_totals(rows,as_of=today)=={'AFN':0,'USD':20}

def test_aging_overdue_ratios():
    assert m.aging_overdue_ratios(rows,as_of=today)=={'AFN':1,'USD':0}

def test_aging_select_bucket():
    assert m.aging_select_bucket(rows,'current',as_of=today)==(rows[1],)

def test_aging_bucket_counts():
    assert m.aging_bucket_counts(rows,as_of=today)['AFN']['1_30']==1

def test_aging_oldest():
    assert m.aging_oldest(rows,as_of=today)=={'AFN':rows[0]['due']}

def test_aging_require_overdue_budget():
    assert m.aging_require_overdue_budget(rows,{'AFN':100},as_of=today)['AFN']==100

def test_aging_comparison():
    assert m.aging_comparison([],rows,as_of=today)['AFN']['1_30']==100
