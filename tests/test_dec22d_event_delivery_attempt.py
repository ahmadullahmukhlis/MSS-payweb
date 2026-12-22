import pytest
from pyweb.event_delivery_attempt import *
T=datetime(2026,1,1,tzinfo=timezone.utc);R=[DeliveryAttempt(1,T,False)];P=attempt_budget_policy();N=T+timedelta(seconds=1)
def test_policy():assert P["maximum_attempts"]==5
def test_deadline():assert attempt_budget_deadline(R,P)==T+timedelta(seconds=300)
def test_plan():assert attempt_budget_plan(R,T,P)["state"]=="waiting"
def test_require():assert attempt_budget_require(R,N,P)["next_attempt"]==2
def test_dispatch():assert attempt_budget_dispatch(R,N,P,lambda n:n)==2
def test_fleet():assert attempt_budget_fleet({"a":R},N,P)["a"]["state"]=="ready"
def test_due():assert attempt_budget_due({"a":R},N,P)==("a",)
def test_counts():assert attempt_budget_counts({"a":R},N,P)=={"ready":1}
def test_next():assert attempt_budget_next({"a":R},T,P)==N
def test_auth():assert attempt_budget_authorized({"a":R},N,P,lambda k,n:n,actor=1,authorize=lambda *_:False)=={}
