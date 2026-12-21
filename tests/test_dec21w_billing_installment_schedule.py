import pytest
from datetime import date
from pyweb.billing_installment_schedule import *
D=date(2026,1,1);S=installment_schedule(100,"USD",D,2)
def payment(state="settled",amount=30,key="a"):return {"id":key,"amount_minor":amount,"currency":"USD","date":D,"state":state}
def test_inventory():
    with pytest.raises(ValueError):installment_payment_inventory([payment(),payment()])
def test_totals():assert installment_payment_totals(S,[payment()],D)["settled"]==30
def test_report():assert installment_payment_report(S,[payment()],D)["outstanding_minor"]==70
def test_statement():assert installment_statement(S,[payment()],D)[0]["outstanding_minor"]==20
def test_aging():assert installment_aging(S,[payment()],date(2026,2,2))["31_60"]==20
def test_transition():assert installment_payment_transition(payment("pending"),payment())["state"]=="settled"
def test_reconcile():
    with pytest.raises(ValueError):installment_payment_reconcile([payment()],[])
def test_admission():
    with pytest.raises(ValueError):installment_payment_admission(S,[payment()],payment("pending",80,"b"),D)
def test_next():assert installment_next_unpaid(S,[payment()],D)["sequence"]==1
def test_paid():
    with pytest.raises(RuntimeError):installment_require_paid(S,[payment()],D)
