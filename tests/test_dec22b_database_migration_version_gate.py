import pytest
import pyweb.database_migration_version_gate as m
P=m.revision_rollout_policy(["a"],["b"])
def test_policy():assert P["before"]==("a",)
def test_state():assert m.revision_rollout_state(["c"],P)=="unexpected"
def test_status(monkeypatch):
    monkeypatch.setattr(m,"current_revisions",lambda _:("a",))
    assert m.revision_rollout_status(None,P)["state"]=="pending"
def test_start(monkeypatch):
    monkeypatch.setattr(m,"current_revisions",lambda _:("c",))
    with pytest.raises(RuntimeError):m.revision_rollout_require_start(None,P)
def test_complete(monkeypatch):
    monkeypatch.setattr(m,"current_revisions",lambda _:("b",))
    assert m.revision_rollout_require_complete(None,P)["state"]=="complete"
def test_fleet(monkeypatch):
    monkeypatch.setattr(m,"current_revisions",lambda _:("b",))
    assert m.revision_rollout_fleet({"x":(None,P)})["x"]["state"]=="complete"
def test_summary():assert m.revision_rollout_summary({"x":{"state":"pending"}})["pending"]==("x",)
def test_gate(monkeypatch):
    monkeypatch.setattr(m,"current_revisions",lambda _:("a",))
    with pytest.raises(RuntimeError):m.revision_rollout_fleet_gate({"x":(None,P)})
def test_progress():assert m.revision_rollout_progress({"x":{"state":"pending"}},{"x":{"state":"complete"}})=={"x":("pending","complete")}
def test_digest():assert len(m.revision_rollout_digest(P))==64
