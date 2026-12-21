import pytest
from pyweb import cli_backup_outbox as outbox
from pyweb.cli_backup_outbox_lifecycle import queue_status, dead_letters, transition, maintenance_preview

ALERTS=[{"severity":"warning","code":"backup_missing","message":"No backup"}]

def test_dead_letter_and_requeue(tmp_path,monkeypatch):
    identifier=outbox.enqueue(tmp_path,ALERTS,["email"])[0]["id"]
    monkeypatch.setattr(outbox,"deliver_alerts",lambda *a,**k:[{"status":"failed"}])
    assert outbox.process(tmp_path,max_runs=1)[0]["status"]=="dead_letter"
    assert dead_letters(tmp_path)[0]["id"]==identifier
    assert outbox.process(tmp_path,retry_failed=True)==[]
    assert outbox.enqueue(tmp_path,ALERTS,["email"])[0]["status"]=="retry_required"
    assert transition(tmp_path,identifier,"requeue",confirmed=True)[0]["runs"]==0
    assert {r["status"]:r["count"] for r in queue_status(tmp_path)}["pending"]==1

def test_cancel(tmp_path):
    identifier=outbox.enqueue(tmp_path,ALERTS,["email"])[0]["id"]
    with pytest.raises(ValueError,match="--yes"):
        transition(tmp_path,identifier,"cancel")
    assert transition(tmp_path,identifier,"cancel",confirmed=True)[0]["status"]=="cancelled"
    assert outbox.process(tmp_path)==[]
    assert maintenance_preview(tmp_path,days=1,now=10**10)[0]["id"]==identifier
    assert len(outbox.history(tmp_path))==1

def test_delivered_immutable(tmp_path,monkeypatch):
    identifier=outbox.enqueue(tmp_path,ALERTS,["email"])[0]["id"]
    monkeypatch.setattr(outbox,"deliver_alerts",lambda *a,**k:[{"status":"delivered"}])
    outbox.process(tmp_path)
    with pytest.raises(ValueError):transition(tmp_path,identifier,"cancel",confirmed=True)
    with pytest.raises(ValueError):transition(tmp_path,identifier,"requeue",confirmed=True)

def test_duplicate_requeue(tmp_path):
    identifier=outbox.enqueue(tmp_path,ALERTS,["email"])[0]["id"]
    transition(tmp_path,identifier,"cancel",confirmed=True)
    outbox.enqueue(tmp_path,ALERTS,["email"])
    with pytest.raises(ValueError,match="same fingerprint"):
        transition(tmp_path,identifier,"requeue",confirmed=True)
