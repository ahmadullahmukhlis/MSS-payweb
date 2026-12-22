import pytest
from contextlib import nullcontext
from types import SimpleNamespace as N
from pyweb.event_consumer_checkpoint import *
C=ConsumerCheckpoint("c")
D=N(transaction=lambda:nullcontext(None))
def test_expected():assert checkpoint_cas_expected(C,1)[1]["offset"]==1
def test_advance():
    with pytest.raises(RuntimeError):checkpoint_cas_advance(C,1,lambda *_:False)
def test_consume():assert checkpoint_cas_consume(D,C,[(1,"x")],lambda *_:None,lambda *_:True).offset==1
def test_reconcile():assert checkpoint_cas_reconcile(C,lambda _:C.advance(1)).offset==1
def test_resume():assert checkpoint_cas_resume(D,C,[(1,"x"),(2,"y")],lambda *_:None,lambda *_:True,lambda _:C.advance(1)).offset==2
def test_lag():assert checkpoint_cas_lag_limit(C,1,1)==1
def test_report():assert checkpoint_cas_batch_report(C,C.advance(2))["processed"]==2
def test_window():assert checkpoint_cas_retry_window(C,[(1,"x")])["target"]["offset"]==1
def test_auth():
    with pytest.raises(PermissionError):checkpoint_cas_authorized(D,C,[],None,None,actor=None,authorize=lambda *_:True)
def test_service():assert checkpoint_cas_service(D,lambda *_:None,lambda *_:True)(C,[(1,"x")]).offset==1
