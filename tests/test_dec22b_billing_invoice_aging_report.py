import pytest
from pyweb.billing_invoice_aging_report import *
T=date(2026,1,1);N=date(2026,1,2)
R=[{"id":"a","currency":"USD","due":T,"outstanding_minor":5}]
def migration():return aging_migrations(R,R,previous_date=T,current_date=N)
def test_index():assert aging_invoice_index(R,as_of=T)["a"]==R[0]
def test_migration():assert migration()[0]["current"]=="1_30"
def test_totals():assert aging_migration_totals(migration())[("USD","current","1_30")]==5
def test_new():assert aging_new_overdue(migration())==("a",)
def test_resolved():assert aging_resolved(aging_migrations(R,[{**R[0],"outstanding_minor":0}],previous_date=T,current_date=N))==("a",)
def test_candidates():assert aging_collection_candidates(R,as_of=N,currency="USD")[0]["id"]=="a"
def test_authorized():assert aging_authorized_candidates(R,as_of=N,currency="USD",actor=1,authorize=lambda *_:False)==()
def test_window():assert aging_due_window(R,as_of=T)=={"USD":5}
def test_currency():assert aging_currency_selection(R,as_of=T,currency="EUR")==()
def test_document():assert aging_snapshot_document(R,as_of=T)["invoices"][0]["due"]=="2026-01-01"
