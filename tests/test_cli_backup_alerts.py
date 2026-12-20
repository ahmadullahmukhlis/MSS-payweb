import json
from io import StringIO
import pytest
from pyweb import cli_backup_alerts as alerts

def report(age=None,event=None):
    return {"latest_pair_age_hours":age,"max_age_hours":24,"latest_recovery_event":event}

def test_missing():
    result=alerts.evaluate_alerts(report(),now=100)
    assert {a["code"] for a in result["alerts"]}=={"backup_missing","recovery_missing"}

def test_stale_and_failed():
    result=alerts.evaluate_alerts(report(30,{"status":"failed","timestamp":0}),max_recovery_age_hours=1,now=7200)
    assert {a["code"] for a in result["alerts"]}=={"backup_stale","recovery_failed","recovery_stale"}

def test_fresh():
    assert alerts.evaluate_alerts(report(1,{"status":"completed","timestamp":100}),now=100)["status"]=="no_alerts"

def test_callback(monkeypatch):
    monkeypatch.setattr(alerts,"health",lambda *a,**k:report())
    received=[]
    monkeypatch.setattr(alerts,"load_handler",lambda name:received.append)
    out=StringIO()
    assert alerts.show_alerts("backups","history",handler="app.alerts:notify",as_json=True,stream=out)==1
    assert received[0]==json.loads(out.getvalue())["alerts"]

def test_callback_failure(monkeypatch):
    monkeypatch.setattr(alerts,"health",lambda *a,**k:report())
    def fail(data):raise RuntimeError("private secret")
    monkeypatch.setattr(alerts,"load_handler",lambda name:fail)
    with pytest.raises(ValueError,match="handler failed"):alerts.show_alerts("backups","history",handler="app.alerts:notify")

def test_invalid_reference():
    with pytest.raises(ValueError):alerts.load_handler("bad;command")
