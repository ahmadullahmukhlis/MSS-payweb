import pytest
from pyweb.billing_installment_schedule import *
T=date(2026,1,1);N=date(2026,3,1);S=installment_schedule(100,"USD",T,2)
def p():return installment_amendment_preview(S,25,N,3)
def test_remaining():assert schedule_total(installment_remaining_schedule(S,25))==75
def test_reschedule():assert schedule_total(installment_reschedule(S,25,N,3))==75
def test_preview():assert p()["paid_minor"]==25
def test_digest():assert len(installment_amendment_digest(p()))==64
def test_confirm():assert len(installment_amendment_confirm(S,25,N,3,installment_amendment_digest(p())))==3
def test_auth():
    with pytest.raises(PermissionError):installment_amendment_authorized(S,25,N,3,actor=None,authorize=lambda *_:True)
def test_comparison():assert installment_amendment_comparison(p())["remaining_minor"]==75
def test_payment():assert installment_payment_preview(S,25,25,T)["after"]["outstanding_minor"]==50
def test_period():assert installment_due_through(S,25,T,T)==25
def test_service():assert installment_amendment_service(lambda *_:True)(1,S,25,N,3)==p()
