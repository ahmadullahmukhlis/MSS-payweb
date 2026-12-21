from pyweb import billing_installment_schedule as m
from datetime import date
import pytest
rows=m.installment_schedule(100,'AFN',date(2026,1,31),3)
today=date(2026,2,28)

def test_validate_schedule():
    assert m.validate_schedule(rows)==rows

def test_schedule_total():
    assert m.schedule_total(rows)==100

def test_schedule_due_rows():
    assert len(m.schedule_due_rows(rows,today))==2

def test_schedule_future_rows():
    assert len(m.schedule_future_rows(rows,today))==1

def test_schedule_next_due():
    assert m.schedule_next_due(rows,today).sequence==3

def test_schedule_payment_allocation():
    assert sum(v['paid_minor'] for v in m.schedule_payment_allocation(rows,40).values())==40

def test_schedule_unpaid_rows():
    assert len(m.schedule_unpaid_rows(rows,100))==0

def test_schedule_overdue_minor():
    assert m.schedule_overdue_minor(rows,0,today)==rows[0].amount_minor

def test_schedule_document():
    assert m.schedule_document(rows)[0]['due']=='2026-01-31'

def test_schedule_from_document():
    assert m.schedule_from_document(m.schedule_document(rows))==rows
