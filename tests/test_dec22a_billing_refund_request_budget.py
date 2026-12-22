import pytest
from pyweb.billing_refund_request_budget import *
E=[{"id":"a","amount_minor":20}]
P=refund_proposal_policy(minimum_remaining=10)
def allow(*_):return True
def plan():return refund_proposal_plan(100,[],E,P)
def test_policy():
    with pytest.raises(ValueError):refund_proposal_policy(minimum=0)
def test_entries():
    with pytest.raises(ValueError):refund_proposal_entries(E+E)
def test_plan():assert plan()["plan"]["remaining_minor"]==80
def test_auth():
    with pytest.raises(PermissionError):refund_proposal_authorize(plan(),actor=None,authorize=allow,payment="p")
def test_digest():assert refund_proposal_digest(plan(),"p")!=refund_proposal_digest(plan(),"q")
def test_preview():assert len(refund_proposal_preview(100,[],E,P,actor=1,authorize=allow,payment="p")["digest"])==64
def test_confirm():
    with pytest.raises(ValueError):refund_proposal_confirm(100,[],E,P,actor=1,authorize=allow,payment="p",expected="0"*64)
def test_report():assert refund_proposal_report(plan())["requested_minor"]==20
def test_select():assert refund_proposal_select(E,["a"])==tuple(E)
def test_service():assert refund_proposal_service(P,allow)(100,[],E,1,"p")["proposal"]==plan()
