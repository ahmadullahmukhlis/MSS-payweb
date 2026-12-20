from datetime import date
from pyweb.billing_installment_schedule import installment_schedule,installment_balance

def test_balance():
    rows=installment_schedule(300,"USD",date(2026,1,1),3)
    assert installment_balance(rows,50,date(2026,2,1))=={"total_minor":300,"paid_minor":50,"outstanding_minor":250,"due_minor":150}
