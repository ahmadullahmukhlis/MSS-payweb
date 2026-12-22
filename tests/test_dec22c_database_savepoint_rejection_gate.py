import pytest
from contextlib import nullcontext
import pyweb.database_savepoint_rejection_gate as m
from fractions import Fraction
P=m.rejection_ratio_policy(.5)
R=m.BatchReport(1,1,((0,True),(1,False)))
class S:
    def in_transaction(self):return True
    def begin_nested(self):return nullcontext()
class DB:
    def transaction(self):return nullcontext(S())
def test_policy():assert P["maximum"]==Fraction(1,2)
def test_report():assert m.rejection_ratio_report(R,P)["ready"]
def test_require():
    with pytest.raises(m.BatchRejected):m.rejection_ratio_require(R,m.rejection_ratio_policy(0))
def test_batch(monkeypatch):
    monkeypatch.setattr(m,"gated_batch",lambda *a,**k:R)
    assert m.ratio_gated_batch(S(),[],str,P)==R
def test_transaction(monkeypatch):
    monkeypatch.setattr(m,"gated_batch",lambda *a,**k:R)
    assert m.ratio_gated_transaction(DB(),[],str,P)==R
def test_authorize():
    with pytest.raises(PermissionError):m.ratio_batch_authorized(S(),[1],str,P,actor=None,authorize=lambda *_:True)
def test_rejected():assert m.rejection_indices(R)==(1,)
def test_accepted():assert m.acceptance_indices(R)==(0,)
def test_retry():assert m.rejection_retry_items(["a","b"],R)==("b",)
def test_document():assert m.rejection_public_document(R,P)["ratio"]=="1/2"
