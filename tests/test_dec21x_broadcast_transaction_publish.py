import pytest
from contextlib import nullcontext
from pyweb.broadcast_transaction_publish import *
E=[("a",{"id":1})]
def P():return fanout_policy({"a":lambda v:isinstance(v,dict)})
def allow(*args):return True
class S:
    def in_transaction(self):return True
    def begin_nested(self):return nullcontext()
def test_policy():
    with pytest.raises(ValueError):fanout_policy({})
def test_prepare():
    with pytest.raises(ValueError):fanout_prepare([("a",1)],P())
def test_expand():assert fanout_expand(["a"],{"id":1},P())[0]["channel"]=="a"
def test_auth():
    with pytest.raises(PermissionError):fanout_authorize(fanout_prepare(E,P()),None,allow)
def test_digest():assert len(fanout_digest(E,P()))==64
def test_report():assert fanout_report(E,P())["count"]==1
def test_publish(monkeypatch):
    import pyweb.broadcast_transaction_publish as m
    monkeypatch.setattr(m,"publish_in_transaction",lambda *a:1)
    assert fanout_publish(S(),E,P(),actor=1,authorize=allow)==(1,)
def test_confirmed():
    with pytest.raises(ValueError):fanout_confirmed(S(),E,P(),actor=1,authorize=allow,expected="bad")
def test_transaction(monkeypatch):
    import pyweb.broadcast_transaction_publish as m
    monkeypatch.setattr(m,"publish_in_transaction",lambda *a:1)
    class DB:
        def transaction(self):return nullcontext(S())
    assert fanout_transaction(DB(),E,P(),actor=1,authorize=allow)==(1,)
def test_limits():
    with pytest.raises(ValueError):fanout_channel_limits(E,P(),{"a":0})
