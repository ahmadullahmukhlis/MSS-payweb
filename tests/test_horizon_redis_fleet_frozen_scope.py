from types import SimpleNamespace
from pyweb import horizon_redis_reports as reports

def test_authorized_scope_is_frozen(monkeypatch):
    names=["a"]
    calls=[]
    def metrics(name):
        calls.append(name)
        return dict.fromkeys(("timestamp_ms","oldest_due_ms",*reports.COUNTS),0)
    queues={key:SimpleNamespace(metrics=lambda key=key:metrics(key)) for key in ("a","b")}
    monkeypatch.setattr(reports,"_registry",lambda value:value)
    def authorize(*args):
        names.append("b")
        return True
    assert list(reports.redis_fleet_report(queues,"owner",authorize,names)["queues"])==["a"]
    assert calls==["a"]
