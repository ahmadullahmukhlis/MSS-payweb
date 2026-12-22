import pytest
from contextlib import nullcontext
from pyweb.broadcast_transaction_publish import *
E=[("a",{"x":1})]
def p():return broadcast_publication_plan(E)
def d():return broadcast_plan_digest(p())
class S:
    def in_transaction(self):return True
    def begin_nested(self):return nullcontext()
class DB:
    def transaction(self):return nullcontext(S())
def test_plan():assert p()==({"channel":"a","payload":{"x":1}},)
def test_digest():assert len(d())==64
def test_auth():
    with pytest.raises(PermissionError):broadcast_plan_authorize(p(),actor=None,authorize=lambda *_:True)
def test_confirm():assert broadcast_plan_confirm(E,d())==p()
def test_publish(monkeypatch):
    import pyweb.broadcast_transaction_publish as m
    monkeypatch.setattr(m,"publish_in_transaction",lambda *_:1)
    assert broadcast_checkpoint_publish(S(),E,d(),actor=1,authorize=lambda *_:True)==(1,)
def test_transaction(monkeypatch):
    import pyweb.broadcast_transaction_publish as m
    monkeypatch.setattr(m,"publish_in_transaction",lambda *_:1)
    assert broadcast_checkpoint_transaction(DB(),E,d(),actor=1,authorize=lambda *_:True)==(1,)
def test_report():assert broadcast_checkpoint_report(p(),[1])["count"]==1
def test_counts():assert broadcast_plan_channel_counts(p())=={"a":1}
def test_filter():assert broadcast_plan_filter(p(),["b"])==()
def test_service():assert callable(broadcast_checkpoint_service(DB(),lambda *_:True))
