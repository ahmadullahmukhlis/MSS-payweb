import pytest
from pyweb import cli_backup_outbox as outbox

ALERTS=[{"severity":"warning","code":"backup_missing","message":"No backup"}]

def test_pending_dedup(tmp_path):
    assert outbox.enqueue(tmp_path,ALERTS,["email"],now=100)[0]["status"]=="queued"
    assert outbox.enqueue(tmp_path,ALERTS,["email"],now=200)[0]["status"]=="suppressed"
    assert len(outbox.history(tmp_path))==1

def test_delivered_cooldown(tmp_path,monkeypatch):
    outbox.enqueue(tmp_path,ALERTS,["webhook"])
    monkeypatch.setattr(outbox,"deliver_alerts",lambda *a,**k:[{"status":"delivered"}])
    assert outbox.process(tmp_path)[0]["status"]=="delivered"
    assert outbox.enqueue(tmp_path,ALERTS,["webhook"])[0]["status"]=="suppressed"
    assert "payload" not in outbox.history(tmp_path)[0]

def test_retry_failed(tmp_path,monkeypatch):
    outbox.enqueue(tmp_path,ALERTS,["email"])
    monkeypatch.setattr(outbox,"deliver_alerts",lambda *a,**k:[{"status":"failed"}])
    assert outbox.process(tmp_path)[0]["status"]=="failed"
    assert outbox.process(tmp_path)==[]
    assert outbox.enqueue(tmp_path,ALERTS,["email"])[0]["status"]=="retry_required"
    monkeypatch.setattr(outbox,"deliver_alerts",lambda *a,**k:[{"status":"delivered"}])
    assert outbox.process(tmp_path,retry_failed=True)[0]["runs"]==2

def test_max_runs(tmp_path,monkeypatch):
    outbox.enqueue(tmp_path,ALERTS,["email"])
    monkeypatch.setattr(outbox,"deliver_alerts",lambda *a,**k:[{"status":"failed"}])
    outbox.process(tmp_path,max_runs=1)
    assert outbox.process(tmp_path,retry_failed=True,max_runs=1)==[]

def test_bad_cooldown(tmp_path):
    with pytest.raises(ValueError):outbox.enqueue(tmp_path,ALERTS,["email"],cooldown_hours=0)
