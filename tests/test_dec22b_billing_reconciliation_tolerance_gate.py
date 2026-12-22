import pytest
from pyweb.billing_reconciliation_tolerance_gate import *
P=reconciliation_review_policy({"USD":1},{"USD":2})
def p():return reconciliation_review_preview([],[],P)
def test_policy():assert P["tolerances"]=={"USD":1}
def test_rows():assert reconciliation_review_rows([],[])==()
def test_kind():assert reconciliation_exception_kind({"expected":("USD",1),"actual":None})=="missing"
def test_counts():assert reconciliation_exception_counts([])=={}
def test_preview():assert p()["gate"]["ready"]
def test_digest():assert len(reconciliation_review_digest(p()))==64
def test_confirm():assert reconciliation_review_confirm([],[],P,reconciliation_review_digest(p()))==p()
def test_authorize():
    with pytest.raises(PermissionError):reconciliation_review_authorize(p(),actor=None,authorize=lambda *_:True)
def test_release():assert reconciliation_review_release(p(),actor=1,authorize=lambda *_:True)["summary"]["ready"]
def test_report():assert reconciliation_review_report(p())["exceptions"]==0
