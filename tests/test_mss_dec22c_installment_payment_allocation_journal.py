from pyweb import billing_installment_schedule as m
from datetime import date
import pytest
day=date(2026,1,1)
schedule=m.installment_schedule(100,'USD',day,2)
payment={'id':'p1','amount_minor':30,'currency':'USD','date':day,'state':'settled'}

def test_installment_payment_documents():
    assert m.installment_payment_documents([payment])[0]['date']=='2026-01-01'

def test_installment_payment_restore():
    assert m.installment_payment_restore(m.installment_payment_documents([payment]))==(payment,)

def test_installment_payment_window():
    assert m.installment_payment_window([payment],day,day)==(payment,)

def test_installment_payment_allocation_journal():
    assert m.installment_payment_allocation_journal(schedule,[payment],day)==({'payment':'p1','sequence':1,'amount_minor':30},)

def test_installment_payment_receipt():
    assert m.installment_payment_receipt(schedule,[payment],'p1',day)['allocations'][0]['amount_minor']==30

def test_installment_payment_reversal_preview():
    assert m.installment_payment_reversal_preview(schedule,[payment],'p1',day)['increase_minor']==30

def test_installment_payment_available():
    assert m.installment_payment_available(schedule,[payment],day)==70

def test_installment_payment_statement_totals():
    assert m.installment_payment_statement_totals(schedule,[payment],day)['outstanding_minor']==70

def test_installment_payment_require_currency():
    assert m.installment_payment_require_currency(schedule,[payment])==(payment,)

def test_installment_payment_require_capacity():
    assert m.installment_payment_require_capacity(schedule,[payment],70,day)==70

