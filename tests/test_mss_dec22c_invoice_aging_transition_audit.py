from pyweb import billing_invoice_aging_report as m
from datetime import date
import pytest
d=date(2026,1,1)
e=date(2026,2,1)
a=[{'id':'a','currency':'USD','due':d,'outstanding_minor':100}]
b=[{**a[0],'outstanding_minor':60}]

def test_aging_invoice_index():
    assert m.aging_invoice_index(a,as_of=e)['a']['outstanding_minor']==100

def test_aging_transition_rows():
    assert m.aging_transition_rows(a,b,previous_date=d,current_date=e)[0]['to_bucket']=='31_60'

def test_aging_transition_totals():
    assert m.aging_transition_totals(a,b,previous_date=d,current_date=e)['USD']['decreased']==40

def test_aging_migration_matrix():
    assert m.aging_migration_matrix(a,b,previous_date=d,current_date=e)['USD'][('current','31_60')]==60

def test_aging_require_nonincreasing():
    assert len(m.aging_require_nonincreasing(a,b,previous_date=d,current_date=e))==1

def test_aging_collectible():
    assert m.aging_collectible(a,as_of=e)[0]['id']=='a'

def test_aging_collection_plan():
    assert m.aging_collection_plan(a,{'USD':50},as_of=e)[0]['amount_minor']==50

def test_aging_invoice_documents():
    assert m.aging_invoice_documents(a,as_of=e)[0]['due']=='2026-01-01'

def test_aging_snapshot_digest():
    assert len(m.aging_snapshot_digest(a,as_of=e))==64

def test_aging_require_snapshot():
    assert m.aging_require_snapshot(a,m.aging_snapshot_digest(a,as_of=e),as_of=e)['USD']['31_60']==100

