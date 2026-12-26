from pyweb.cashier_refund_detail import refund_settlement_report
from pyweb.billing_advanced import StripeBilling

def row(id,amount,status):
    data=dict.fromkeys(StripeBilling.REFUND_FIELDS)
    data.update(id=id,payment_intent="pi_test",amount=amount,currency="usd",status=status,created=1)
    return data

def test_pending_vs_settled():
    rows=[row("re_a",40,"succeeded"),row("re_b",30,"pending"),row("re_c",10,"failed")]
    result=refund_settlement_report("pi_test",rows,currency="usd",received_minor=100)
    assert result["remaining_minor"]==60
    assert result["pending_minor"]==30 and result["unallocated_minor"]==30
    assert not result["settled"] and result["terminal_count"]==2
    assert refund_settlement_report("pi_test",rows,currency="usd",received_minor=50)["pending_exceeds_remaining"]
