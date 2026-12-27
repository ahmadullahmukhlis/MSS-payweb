import pytest
from pyweb.http_conditional_polling import ConditionalPoller,PollSnapshot
def poller():return ConditionalPoller(None,"/x")
def test_restore():
    p=poller();p.restore(PollSnapshot('"x"',b"{}"));assert p.snapshot.body==b"{}"
def test_has():assert not poller().has_snapshot()
def test_digest():
    p=poller();p.restore(PollSnapshot('"x"',b"{}"));assert len(p.snapshot_digest())==64
def test_json():
    p=poller();p.restore(PollSnapshot('"x"',b"{}"));assert p.snapshot_json()=={}
def test_until(monkeypatch):
    p=poller();monkeypatch.setattr(p,"changes",lambda **kw:iter(()));assert p.poll_until_change() is None
